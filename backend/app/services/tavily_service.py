"""
Tavily housing search service.
Searches for housing programs relevant to the client, scores by relevancy,
and returns structured results to feed into Neo4j and the dashboard.
"""
import uuid
import httpx
from app.config import get_settings

settings = get_settings()

SEARCH_QUERIES = [
    "emergency shelter {location} homeless apply",
    "rapid rehousing program {location} eligibility",
    "transitional housing {location} homeless",
    "HUD housing voucher {location} waitlist apply",
    "permanent supportive housing {location} disability",
    "veteran housing assistance {location} VASH",
    "family shelter {location} children homeless",
]

RELEVANCY_KEYWORDS = {
    "veteran": ["veteran", "vash", "va housing", "military"],
    "family": ["family", "children", "kids", "single parent"],
    "disability": ["disability", "mental health", "supportive housing", "psh"],
    "youth": ["youth", "young adult", "18-24", "aged out"],
    "emergency": ["emergency", "crisis", "immediate", "tonight"],
}


async def search_housing_programs(client_data: dict, max_results: int = 10) -> list[dict]:
    """
    Search Tavily for housing programs matched to client profile.
    Returns list of {id, name, url, description, relevancy_score, source}
    """
    location = client_data.get("location", "United States")
    queries = _build_queries(client_data, location)

    all_results = []
    seen_urls = set()

    async with httpx.AsyncClient(timeout=20.0) as http_client:
        for query in queries[:4]:  # Limit API calls
            try:
                resp = await http_client.post(
                    "https://api.tavily.com/search",
                    headers={"Content-Type": "application/json"},
                    json={
                        "api_key": settings.tavily_api_key,
                        "query": query,
                        "search_depth": "advanced",
                        "include_answer": True,
                        "include_raw_content": False,
                        "max_results": 5,
                        "include_domains": [
                            "211.org", "hud.gov", "hudexchange.info", "va.gov",
                            "benefits.gov", "nhchc.org", "endhomelessness.org",
                        ],
                    }
                )
                resp.raise_for_status()
                data = resp.json()

                for result in data.get("results", []):
                    url = result.get("url", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)

                    relevancy = _compute_relevancy(result, client_data)
                    all_results.append({
                        "id": str(uuid.uuid4()),
                        "name": result.get("title", "Housing Program"),
                        "url": url,
                        "description": result.get("content", "")[:500],
                        "relevancy_score": relevancy,
                        "tavily_source": True,
                        "organization": _extract_org(url),
                        "program_type": _infer_program_type(result.get("title", "") + result.get("content", "")),
                        "location": location,
                    })
            except Exception:
                continue

    all_results.sort(key=lambda x: x["relevancy_score"], reverse=True)
    return all_results[:max_results]


def _build_queries(client_data: dict, location: str) -> list[str]:
    queries = []
    for template in SEARCH_QUERIES:
        q = template.format(location=location)
        if client_data.get("veteran_status") == "yes" and "veteran" not in q:
            continue
        if client_data.get("has_children") == "yes" and "family" in template:
            queries.insert(0, q)
        else:
            queries.append(q)
    return queries


def _compute_relevancy(result: dict, client_data: dict) -> float:
    text = (result.get("title", "") + " " + result.get("content", "")).lower()
    score = result.get("score", 0.5)  # Tavily's own relevancy score
    bonus = 0.0

    veteran = client_data.get("veteran_status") == "yes"
    has_family = client_data.get("has_children") == "yes"
    has_disability = client_data.get("disability_status") == "yes"
    age = client_data.get("age", 30)

    for kw in RELEVANCY_KEYWORDS.get("veteran" if veteran else "emergency", []):
        if kw in text:
            bonus += 0.1
    if has_family:
        for kw in RELEVANCY_KEYWORDS["family"]:
            if kw in text:
                bonus += 0.1
    if has_disability:
        for kw in RELEVANCY_KEYWORDS["disability"]:
            if kw in text:
                bonus += 0.1
    if isinstance(age, int) and 16 <= age <= 24:
        for kw in RELEVANCY_KEYWORDS["youth"]:
            if kw in text:
                bonus += 0.1

    return min(1.0, score + bonus)


def _extract_org(url: str) -> str:
    try:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.replace("www.", "")
        return domain
    except Exception:
        return ""


def _infer_program_type(text: str) -> str:
    text = text.lower()
    if "emergency" in text or "shelter" in text:
        return "emergency"
    if "transitional" in text:
        return "transitional"
    if "permanent" in text or "supportive" in text:
        return "permanent_supportive"
    if "rapid rehousing" in text or "rapid re-housing" in text:
        return "rapid_rehousing"
    if "voucher" in text or "section 8" in text:
        return "voucher"
    return "general"

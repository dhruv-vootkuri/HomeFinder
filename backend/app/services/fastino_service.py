"""
Fastino eligibility classifier.
Fastino is an LLM inference API — we prompt a fast model with structured client data
and housing program criteria, returning eligibility predictions with confidence scores.
F1 is tracked via ground truth labels when available.
"""
import json
import httpx
from typing import Optional
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()

# Standard housing programs with structured eligibility criteria
HOUSING_PROGRAMS_CRITERIA = {
    "section8": {
        "name": "Section 8 Housing Choice Voucher",
        "criteria": {
            "max_income_pct_ami": 50,
            "requires_citizenship": True,
            "disqualifying_criminal": ["sex_offender", "meth_manufacture"],
            "min_age": 18,
            "notes": "Priority for extremely low-income (30% AMI). Local PHA waitlists may be closed."
        }
    },
    "vash": {
        "name": "HUD-VASH (Veterans Affairs Supportive Housing)",
        "criteria": {
            "veteran_required": True,
            "max_income_pct_ami": 50,
            "requires_va_eligible": True,
            "notes": "Must be veteran eligible for VA healthcare and homeless or at risk."
        }
    },
    "esg": {
        "name": "Emergency Solutions Grant (ESG)",
        "criteria": {
            "max_income_pct_ami": 30,
            "currently_homeless_required": True,
            "notes": "Covers emergency shelter, rapid rehousing, homelessness prevention."
        }
    },
    "coc_rapid_rehousing": {
        "name": "CoC Rapid Rehousing",
        "criteria": {
            "max_income_pct_ami": 30,
            "currently_homeless_required": True,
            "notes": "Short-term rental assistance + services to quickly move to permanent housing."
        }
    },
    "psh": {
        "name": "Permanent Supportive Housing (PSH)",
        "criteria": {
            "disability_required": True,
            "chronically_homeless_preferred": True,
            "notes": "For people with disabilities who are chronically homeless (1yr+ or 4 episodes in 3 years)."
        }
    },
    "transitional_housing": {
        "name": "Transitional Housing",
        "criteria": {
            "max_stay_months": 24,
            "sobriety_may_be_required": True,
            "notes": "Temporary housing with services; may require sobriety or program participation."
        }
    },
    "family_shelter": {
        "name": "Family Emergency Shelter",
        "criteria": {
            "family_required": True,
            "notes": "Requires dependent children. Priority for families with young children."
        }
    },
    "youth_shelter": {
        "name": "Youth/Young Adult Housing",
        "criteria": {
            "max_age": 24,
            "min_age": 16,
            "notes": "For youth experiencing homelessness, aged 16-24."
        }
    }
}


def build_eligibility_prompt(client_data: dict, program_id: str, criteria: dict) -> str:
    return f"""You are an expert housing eligibility screener. Given a client profile and program criteria, determine eligibility.

CLIENT PROFILE:
- Name: {client_data.get('name', 'Unknown')}
- Age: {client_data.get('age', 'Unknown')}
- Location: {client_data.get('location', 'Unknown')}
- Family size: {client_data.get('family_size', 1)}
- Has children: {client_data.get('has_children', 'unknown')}
- Veteran status: {client_data.get('veteran_status', 'unknown')}
- Disability status: {client_data.get('disability_status', 'unknown')}
- Monthly income: ${client_data.get('monthly_income', 0) or 0}
- Employment: {client_data.get('employment_status', 'unemployed')}
- Length of homelessness: {client_data.get('length_of_homelessness', 'unknown')}
- Current situation: {client_data.get('current_situation', 'homeless')}
- Citizenship: {client_data.get('citizenship_status', 'unknown')}
- Existing benefits: {client_data.get('existing_benefits', [])}
- Criminal history: {client_data.get('criminal_history', 'unknown')}
- Health conditions: {client_data.get('health_conditions', [])}
- Has ID: {client_data.get('has_id', 'unknown')}
- Has proof of income: {client_data.get('has_proof_of_income', 'unknown')}

PROGRAM: {program_id}
ELIGIBILITY CRITERIA:
{json.dumps(criteria, indent=2)}

Analyze eligibility carefully. Missing documents (no ID, no proof of income) should REDUCE confidence but not automatically disqualify — many programs assist with document recovery.

Return ONLY valid JSON:
{{
  "eligible": true/false,
  "confidence": 0.0-1.0,
  "reasons": ["reason1", "reason2"],
  "barriers": ["barrier1"],
  "recommended_actions": ["action1"]
}}"""


async def classify_eligibility(client_data: dict) -> dict:
    """
    Run eligibility classification for all programs.
    Returns: {program_id: {eligible, confidence, reasons, barriers, recommended_actions}}
    """
    results = {}
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    # Try Fastino first, fall back to OpenAI
    use_fastino = bool(settings.fastino_api_key)

    for program_id, program_info in HOUSING_PROGRAMS_CRITERIA.items():
        prompt = build_eligibility_prompt(client_data, program_id, program_info["criteria"])

        try:
            if use_fastino:
                result = await _classify_with_fastino(prompt)
            else:
                result = await _classify_with_openai(client, prompt)

            result["program_name"] = program_info["name"]
            results[program_id] = result

        except Exception as e:
            results[program_id] = {
                "eligible": False,
                "confidence": 0.0,
                "reasons": [f"Classification error: {str(e)}"],
                "barriers": [],
                "recommended_actions": [],
                "program_name": program_info["name"],
            }

    return results


async def _classify_with_fastino(prompt: str) -> dict:
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        resp = await http_client.post(
            f"{settings.fastino_api_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.fastino_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "fastino-mixtral-8x7b",
                "messages": [
                    {"role": "system", "content": "You are a housing eligibility classifier. Return valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
            }
        )
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)


async def _classify_with_openai(client: AsyncOpenAI, prompt: str) -> dict:
    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a housing eligibility classifier. Return valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)


def compute_f1_score(predictions: dict, ground_truth: dict) -> dict:
    """
    Compute per-program and macro F1 score.
    predictions: {program_id: {"eligible": bool, "confidence": float}}
    ground_truth: {program_id: bool}
    Returns: {per_program: {program_id: f1}, macro_f1, precision, recall}
    """
    if not ground_truth:
        return {"macro_f1": None, "per_program": {}, "note": "No ground truth available"}

    tp = fp = fn = 0
    per_program = {}

    for prog_id, truth in ground_truth.items():
        pred = predictions.get(prog_id, {}).get("eligible", False)
        if pred and truth:
            tp += 1
            per_program[prog_id] = 1.0
        elif pred and not truth:
            fp += 1
            per_program[prog_id] = 0.0
        elif not pred and truth:
            fn += 1
            per_program[prog_id] = 0.0
        else:
            per_program[prog_id] = 1.0  # TN — correct non-prediction

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "macro_f1": round(f1, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "tp": tp, "fp": fp, "fn": fn,
        "per_program": per_program,
    }


def get_program_list() -> list:
    return [{"id": k, "name": v["name"], "criteria": v["criteria"]} for k, v in HOUSING_PROGRAMS_CRITERIA.items()]

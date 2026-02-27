"""
Yutori service — automated form submission.
Yutori is a computer-use/automation API that navigates housing program websites
and fills out application forms on behalf of the client.
"""
import httpx
from app.config import get_settings

settings = get_settings()


async def submit_application(client_data: dict, program: dict) -> dict:
    """
    Submit a housing application automatically using Yutori.
    Returns: {job_id, status, message}
    """
    payload = _build_yutori_payload(client_data, program)

    try:
        async with httpx.AsyncClient(timeout=30.0) as http_client:
            resp = await http_client.post(
                f"{settings.yutori_api_url}/jobs",
                headers={
                    "Authorization": f"Bearer {settings.yutori_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "job_id": data.get("id") or data.get("job_id"),
                "status": data.get("status", "queued"),
                "message": data.get("message", "Application queued for submission"),
            }
    except httpx.HTTPStatusError as e:
        return {"job_id": None, "status": "failed", "message": f"Yutori API error: {e.response.text}"}
    except Exception as e:
        return {"job_id": None, "status": "failed", "message": str(e)}


async def get_job_status(job_id: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=15.0) as http_client:
            resp = await http_client.get(
                f"{settings.yutori_api_url}/jobs/{job_id}",
                headers={"Authorization": f"Bearer {settings.yutori_api_key}"}
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "job_id": job_id,
                "status": data.get("status", "unknown"),
                "result": data.get("result"),
                "screenshots": data.get("screenshots", []),
                "message": data.get("message", ""),
            }
    except Exception as e:
        return {"job_id": job_id, "status": "error", "message": str(e)}


def _build_yutori_payload(client_data: dict, program: dict) -> dict:
    """
    Build the Yutori task payload — describes what the agent should do on the target URL.
    """
    name_parts = (client_data.get("name") or "").split()
    first_name = name_parts[0] if name_parts else ""
    last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

    applicant_info = {
        "first_name": first_name,
        "last_name": last_name,
        "phone": client_data.get("phone_number", ""),
        "age": client_data.get("age", ""),
        "family_size": client_data.get("family_size", 1),
        "monthly_income": client_data.get("monthly_income", 0),
        "veteran": client_data.get("veteran_status") == "yes",
        "disability": client_data.get("disability_status") == "yes",
        "has_children": client_data.get("has_children") == "yes",
        "current_situation": client_data.get("current_situation", "Currently experiencing homelessness"),
        "location": client_data.get("location", ""),
    }

    return {
        "type": "form_submission",
        "url": program.get("application_url") or program.get("url"),
        "task_description": (
            f"Navigate to the housing application form at the given URL. "
            f"Fill out the application for {applicant_info['first_name']} {applicant_info['last_name']}. "
            f"Use the provided applicant information to complete all required fields. "
            f"If a field is not available in the applicant info, leave it blank rather than guessing. "
            f"Submit the form when all required fields are filled."
        ),
        "applicant_data": applicant_info,
        "program_name": program.get("name", ""),
        "take_screenshot": True,
        "max_steps": 20,
    }

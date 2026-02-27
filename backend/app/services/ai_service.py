"""
AI service — manages the voice conversation flow using OpenAI.
Drives the Twilio voice agent conversation, extracting structured data from responses.
"""
import json
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()

CONVERSATION_QUESTIONS = [
    {
        "id": "name",
        "question": "Hi, I'm here to help you find housing assistance. Can you start by telling me your first and last name?",
        "field": "name",
        "type": "text",
    },
    {
        "id": "location",
        "question": "Thank you. What city and state are you currently in, or where would you prefer to find housing?",
        "field": "location",
        "type": "text",
    },
    {
        "id": "situation",
        "question": "Can you briefly describe your current housing situation? For example, are you sleeping outside, in a shelter, or staying with someone temporarily?",
        "field": "current_situation",
        "type": "text",
    },
    {
        "id": "duration",
        "question": "How long have you been without stable housing?",
        "field": "length_of_homelessness",
        "type": "choice",
        "choices": ["less than a month", "1 to 6 months", "6 months to a year", "more than a year"],
    },
    {
        "id": "family",
        "question": "Do you have any children or family members who would be living with you?",
        "field": "has_children",
        "type": "yes_no",
    },
    {
        "id": "family_size",
        "question": "Including yourself, how many people would need housing?",
        "field": "family_size",
        "type": "number",
    },
    {
        "id": "veteran",
        "question": "Have you ever served in the United States military?",
        "field": "veteran_status",
        "type": "yes_no",
    },
    {
        "id": "disability",
        "question": "Do you have any physical or mental health disabilities that affect your daily life?",
        "field": "disability_status",
        "type": "yes_no",
    },
    {
        "id": "income",
        "question": "Do you have any monthly income? If yes, approximately how much per month?",
        "field": "monthly_income",
        "type": "text",
    },
    {
        "id": "benefits",
        "question": "Are you currently receiving any government benefits, such as Social Security, food stamps, or disability payments?",
        "field": "existing_benefits",
        "type": "text",
    },
    {
        "id": "documents",
        "question": "Do you have a government-issued ID like a driver's license or state ID available right now?",
        "field": "has_id",
        "type": "yes_no",
    },
    {
        "id": "age",
        "question": "How old are you?",
        "field": "age",
        "type": "number",
    },
    {
        "id": "health",
        "question": "Are there any health or medical issues we should know about to find the right housing support for you?",
        "field": "health_conditions",
        "type": "text",
    },
    {
        "id": "closing",
        "question": (
            "Thank you so much for sharing that with me. I'm now going to search for housing programs that match your situation. "
            "A caseworker will review the results and reach out to you. Is there anything else urgent you'd like me to note?"
        ),
        "field": "notes",
        "type": "text",
    },
]


def get_question_by_index(index: int) -> dict | None:
    if index < len(CONVERSATION_QUESTIONS):
        return CONVERSATION_QUESTIONS[index]
    return None


def get_question_by_id(question_id: str) -> tuple[dict | None, int]:
    for i, q in enumerate(CONVERSATION_QUESTIONS):
        if q["id"] == question_id:
            return q, i
    return None, -1


async def extract_field_value(question: dict, user_response: str) -> dict:
    """
    Extract structured field value from a raw speech response.
    Returns {field_name: value} or {field_name: None} if unclear.
    """
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    field = question["field"]
    q_type = question["type"]

    system_prompt = f"""Extract the answer to a housing intake question from a spoken response.
Question: {question['question']}
Field to extract: {field}
Expected type: {q_type}

Rules:
- For yes_no: return "yes", "no", or "unknown"
- For number: return an integer or null
- For text: return a clean, normalized string
- For choice, pick the closest matching option from: {question.get('choices', [])}
- Return ONLY valid JSON: {{"{field}": <value>}}"""

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_response}
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(response.choices[0].message.content)
    except Exception:
        return {field: None}


async def transcribe_audio(audio_url: str) -> str:
    """Transcribe audio from URL using OpenAI Whisper."""
    import httpx, tempfile, os
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    async with httpx.AsyncClient() as http_client:
        resp = await http_client.get(audio_url)
        resp.raise_for_status()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(resp.content)
        tmp_path = f.name

    try:
        with open(tmp_path, "rb") as audio_file:
            transcription = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text"
            )
        return transcription
    finally:
        os.unlink(tmp_path)


async def build_client_summary(client_data: dict) -> str:
    """Generate a natural language summary of the client for case workers."""
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Summarize a housing intake profile for a case worker in 3-4 sentences. Be empathetic and focused on key housing needs."},
            {"role": "user", "content": json.dumps(client_data, indent=2)}
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content

import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Form, Request, BackgroundTasks
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.client import Client
from app.models.call import CallSession
from app.services import twilio_service, ai_service, modulate_service, neo4j_service

router = APIRouter(prefix="/api/calls", tags=["calls"])


@router.post("/initiate")
async def initiate_call(
    phone_number: str,
    client_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    session_id = str(uuid.uuid4())
    call_session = CallSession(
        id=session_id, client_id=client_id, call_status="initiated",
        conversation_history=[], extracted_data={}, emotion_segments=[], sentiment_scores=[]
    )
    db.add(call_session)
    await db.commit()

    try:
        twilio_sid = twilio_service.initiate_call(phone_number, session_id)
        call_session.twilio_call_sid = twilio_sid
        call_session.call_status = "in-progress"
        await db.commit()
    except Exception as e:
        call_session.call_status = "failed"
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to initiate call: {str(e)}")

    await neo4j_service.upsert_call_session(session_id, client_id, "in-progress")
    return {"session_id": session_id, "twilio_call_sid": call_session.twilio_call_sid, "status": "initiated"}


@router.post("/voice")
async def voice_webhook(request: Request, session_id: str, db: AsyncSession = Depends(get_db)):
    """Initial Twilio webhook — returns greeting TwiML."""
    twiml = twilio_service.build_greeting_twiml(session_id)
    return Response(content=twiml, media_type="application/xml")


@router.post("/gather")
async def gather_webhook(
    request: Request,
    session_id: str,
    question_index: int,
    db: AsyncSession = Depends(get_db),
    background_tasks: BackgroundTasks = None,
):
    """Handle speech input from Twilio Gather and advance conversation."""
    form = await request.form()
    speech_result = form.get("SpeechResult", "")
    confidence = form.get("Confidence", "0")

    session = await db.execute(select(CallSession).where(CallSession.id == session_id))
    session = session.scalar_one_or_none()
    if not session:
        vr = twilio_service.build_question_twiml("Sorry, we encountered an error. Goodbye.", session_id, 0, is_final=True)
        return Response(content=vr, media_type="application/xml")

    # Get the question that was just answered
    question = ai_service.get_question_by_index(question_index)
    if question and speech_result:
        extracted = await ai_service.extract_field_value(question, speech_result)
        history = session.conversation_history or []
        history.append({
            "role": "client",
            "question_id": question["id"],
            "content": speech_result,
            "extracted": extracted,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        session.conversation_history = history

        # Merge extracted data
        data = session.extracted_data or {}
        data.update(extracted)
        session.extracted_data = data

        transcript = session.full_transcript or ""
        transcript += f"\nCaseworker AI: {question['question']}\nClient: {speech_result}"
        session.full_transcript = transcript

    next_index = question_index + 1
    next_question = ai_service.get_question_by_index(next_index)

    if not next_question:
        # Final question answered — close call
        twiml = twilio_service.build_question_twiml("", session_id, next_index, is_final=True)
        session.call_status = "completed"
        session.ended_at = datetime.now(timezone.utc)
        await db.commit()
        return Response(content=twiml, media_type="application/xml")

    is_last = ai_service.get_question_by_index(next_index + 1) is None
    twiml = twilio_service.build_question_twiml(next_question["question"], session_id, next_index, is_final=False)
    await db.commit()
    return Response(content=twiml, media_type="application/xml")


@router.post("/status")
async def status_webhook(request: Request, session_id: str, db: AsyncSession = Depends(get_db)):
    """Twilio status callback — updates call status."""
    form = await request.form()
    call_status = form.get("CallStatus", "")
    duration = form.get("CallDuration")

    session = await db.execute(select(CallSession).where(CallSession.id == session_id))
    session = session.scalar_one_or_none()
    if session:
        session.call_status = call_status
        if duration:
            session.duration_seconds = float(duration)
        if call_status in ("completed", "failed", "no-answer", "busy"):
            session.ended_at = datetime.now(timezone.utc)
        await db.commit()
        await neo4j_service.upsert_call_session(session_id, session.client_id, call_status, session.duration_seconds)

        if call_status == "completed":
            await _finalize_call(session, db)

    return Response(content="OK", media_type="text/plain")


@router.post("/recording")
async def recording_webhook(
    request: Request,
    session_id: str,
    db: AsyncSession = Depends(get_db),
    background_tasks: BackgroundTasks = None
):
    """Twilio recording callback — triggers Modulate emotion analysis."""
    form = await request.form()
    recording_url = form.get("RecordingUrl", "")
    recording_sid = form.get("RecordingSid", "")

    session = await db.execute(select(CallSession).where(CallSession.id == session_id))
    session = session.scalar_one_or_none()
    if session and recording_url:
        session.recording_url = recording_url + ".mp3"
        await db.commit()

        # Run Modulate analysis in background
        if background_tasks:
            background_tasks.add_task(_analyze_recording, session_id, recording_url + ".mp3")

    return Response(content="OK", media_type="text/plain")


@router.get("/{session_id}")
async def get_call_session(session_id: str, db: AsyncSession = Depends(get_db)):
    session = await db.execute(select(CallSession).where(CallSession.id == session_id))
    session = session.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Call session not found")
    return {
        "id": session.id, "client_id": session.client_id, "status": session.call_status,
        "transcript": session.full_transcript, "extracted_data": session.extracted_data,
        "emotion_segments": session.emotion_segments, "dominant_emotion": session.dominant_emotion,
        "urgency_score": session.urgency_score, "sentiment_scores": session.sentiment_scores,
        "duration_seconds": session.duration_seconds, "started_at": session.started_at,
        "ended_at": session.ended_at,
    }


async def _analyze_recording(session_id: str, recording_url: str):
    """Background task: run Modulate analysis and update session."""
    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        session = await db.execute(select(CallSession).where(CallSession.id == session_id))
        session = session.scalar_one_or_none()
        if not session:
            return

        emotion_data = await modulate_service.analyze_audio_emotion(recording_url, session.duration_seconds)
        session.emotion_segments = emotion_data.get("segments", [])
        session.dominant_emotion = emotion_data.get("dominant_emotion")
        session.urgency_score = emotion_data.get("urgency_score")

        if session.full_transcript:
            sentiment = await modulate_service.analyze_transcript_sentiment(session.full_transcript)
            session.sentiment_scores = sentiment

        # Update client urgency
        client = await db.get(Client, session.client_id)
        if client:
            client.emotion_summary = {
                "dominant": emotion_data.get("dominant_emotion"),
                "urgency": emotion_data.get("urgency_score"),
                "valence": emotion_data.get("valence"),
                "arousal": emotion_data.get("arousal"),
            }
            client.urgency_score = emotion_data.get("urgency_score")

        await db.commit()


async def _finalize_call(session: CallSession, db: AsyncSession):
    """Merge extracted call data into client record after call ends."""
    client = await db.get(Client, session.client_id)
    if not client or not session.extracted_data:
        return
    data = session.extracted_data
    field_map = {
        "name": "name", "location": "location", "current_situation": "current_situation",
        "length_of_homelessness": "length_of_homelessness", "has_children": "has_children",
        "family_size": "family_size", "veteran_status": "veteran_status", "disability_status": "disability_status",
        "monthly_income": "monthly_income", "existing_benefits": "existing_benefits", "has_id": "has_id",
        "age": "age", "health_conditions": "health_conditions", "notes": "notes",
    }
    for extracted_field, client_field in field_map.items():
        val = data.get(extracted_field)
        if val is not None:
            setattr(client, client_field, val)
    client.status = "processing"
    await db.commit()

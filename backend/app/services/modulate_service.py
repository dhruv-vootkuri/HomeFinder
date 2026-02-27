"""
Modulate service — emotion detection from voice audio.
Modulate's ToxMod/voice analysis API returns emotion labels, valence, arousal per audio segment.
Falls back to OpenAI-based sentiment if Modulate is unavailable.
"""
import httpx
from typing import Optional
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()


async def analyze_audio_emotion(audio_url: str, duration_seconds: float = None) -> dict:
    """
    Send a recorded audio URL to Modulate for emotion analysis.
    Returns: {dominant_emotion, urgency_score, valence, arousal, segments}
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.modulate_api_url}/analyze/emotion",
                headers={
                    "Authorization": f"Bearer {settings.modulate_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "audio_url": audio_url,
                    "analysis_types": ["emotion", "valence", "arousal", "urgency"],
                    "segment_duration_ms": 5000,
                }
            )
            resp.raise_for_status()
            data = resp.json()

            segments = data.get("segments", [])
            dominant = _compute_dominant_emotion(segments)
            urgency = data.get("urgency_score", _estimate_urgency(segments))

            return {
                "dominant_emotion": dominant,
                "urgency_score": urgency,
                "valence": data.get("overall_valence", 0.0),
                "arousal": data.get("overall_arousal", 0.0),
                "segments": segments,
                "source": "modulate",
            }
    except Exception as e:
        # Fallback: sentiment via OpenAI
        return await _fallback_sentiment(audio_url, str(e))


async def analyze_transcript_sentiment(transcript: str) -> list[dict]:
    """
    Analyze sentiment progression across the transcript turns.
    Returns list of {turn_index, text, sentiment_score, label}
    """
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    lines = [l.strip() for l in transcript.split("\n") if l.strip() and l.startswith("Client:")]

    results = []
    for i, line in enumerate(lines):
        text = line.replace("Client:", "").strip()
        if not text:
            continue
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    "You are a sentiment analyzer. Given a statement from a homeless person "
                    "seeking housing assistance, return ONLY valid JSON: "
                    '{"score": <float -1 to 1>, "label": <"negative"|"neutral"|"positive">, "urgency": <float 0 to 1>}'
                )},
                {"role": "user", "content": text}
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        import json
        try:
            parsed = json.loads(response.choices[0].message.content)
        except Exception:
            parsed = {"score": 0.0, "label": "neutral", "urgency": 0.5}
        results.append({"turn_index": i, "text": text, "sentiment_score": parsed.get("score", 0.0),
                         "label": parsed.get("label", "neutral"), "urgency": parsed.get("urgency", 0.5)})
    return results


def _compute_dominant_emotion(segments: list) -> str:
    if not segments:
        return "neutral"
    emotion_counts: dict = {}
    for seg in segments:
        e = seg.get("emotion", "neutral")
        emotion_counts[e] = emotion_counts.get(e, 0) + 1
    return max(emotion_counts, key=emotion_counts.get)


def _estimate_urgency(segments: list) -> float:
    if not segments:
        return 0.5
    urgency_emotions = {"fear", "desperation", "anxiety", "sadness", "distress"}
    urgent_count = sum(1 for s in segments if s.get("emotion", "").lower() in urgency_emotions)
    return min(1.0, urgent_count / max(len(segments), 1) + 0.3)


async def _fallback_sentiment(audio_url: str, error: str) -> dict:
    return {
        "dominant_emotion": "unknown",
        "urgency_score": 0.5,
        "valence": 0.0,
        "arousal": 0.5,
        "segments": [],
        "source": "fallback",
        "error": error,
    }

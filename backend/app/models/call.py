from sqlalchemy import Column, String, DateTime, JSON, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base


class CallSession(Base):
    __tablename__ = "call_sessions"

    id = Column(String, primary_key=True)           # UUID / Twilio Call SID
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    twilio_call_sid = Column(String, nullable=True, unique=True)

    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    ended_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, nullable=True)

    # Conversation state
    conversation_history = Column(JSON, default=list)  # [{role, content, timestamp}]
    current_question_index = Column(String, default="greeting")
    call_status = Column(String, default="initiated")  # initiated, in-progress, completed, failed

    # Transcription
    full_transcript = Column(Text, nullable=True)
    recording_url = Column(String, nullable=True)

    # Emotion data from Modulate (per-segment)
    emotion_segments = Column(JSON, default=list)    # [{start, end, emotion, confidence, valence, arousal}]
    dominant_emotion = Column(String, nullable=True)
    urgency_score = Column(Float, nullable=True)

    # Sentiment analysis per turn
    sentiment_scores = Column(JSON, default=list)   # [{turn, score, label}]

    # Extracted answers
    extracted_data = Column(JSON, default=dict)      # Structured answers from conversation

    client = relationship("Client", back_populates="call_sessions")

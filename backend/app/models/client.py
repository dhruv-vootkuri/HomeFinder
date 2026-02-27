from sqlalchemy import Column, String, Integer, DateTime, JSON, Float, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base


class Client(Base):
    __tablename__ = "clients"

    id = Column(String, primary_key=True)  # UUID
    name = Column(String, nullable=True)
    phone_number = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Demographics collected during call
    age = Column(Integer, nullable=True)
    family_size = Column(Integer, nullable=True)
    location = Column(String, nullable=True)        # City/state they're in
    veteran_status = Column(String, nullable=True)   # "yes", "no", "unknown"
    disability_status = Column(String, nullable=True)
    monthly_income = Column(Float, nullable=True)
    employment_status = Column(String, nullable=True)
    current_situation = Column(Text, nullable=True)  # Short description of situation
    length_of_homelessness = Column(String, nullable=True)  # "< 1 month", "1-6 months", etc.
    has_children = Column(String, nullable=True)
    citizenship_status = Column(String, nullable=True)
    existing_benefits = Column(JSON, nullable=True)  # ["SNAP", "SSI", etc.]
    criminal_history = Column(String, nullable=True)  # "yes", "no", "unknown"
    health_conditions = Column(JSON, nullable=True)   # ["mental_health", "substance_use", etc.]
    preferred_location = Column(String, nullable=True)

    # Documents
    has_id = Column(String, nullable=True)           # "yes", "no"
    has_proof_of_income = Column(String, nullable=True)
    has_social_security = Column(String, nullable=True)
    documents_notes = Column(Text, nullable=True)

    # Emotion & sentiment data from call
    emotion_summary = Column(JSON, nullable=True)     # {"dominant": "anxious", "urgency": 0.85, ...}
    sentiment_trajectory = Column(JSON, nullable=True) # [{timestamp, sentiment_score}, ...]
    urgency_score = Column(Float, nullable=True)      # 0.0 - 1.0, higher = more urgent

    # Eligibility results from Fastino
    eligibility_scores = Column(JSON, nullable=True)  # {"program_id": {"eligible": true, "confidence": 0.9}}
    f1_ground_truth = Column(JSON, nullable=True)     # For evaluation: {"program_id": true/false}

    # Status
    status = Column(String, default="pending")        # pending, processing, complete
    notes = Column(Text, nullable=True)

    # Relationships
    call_sessions = relationship("CallSession", back_populates="client", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="client", cascade="all, delete-orphan")

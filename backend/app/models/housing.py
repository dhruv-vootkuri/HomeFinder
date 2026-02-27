from sqlalchemy import Column, String, DateTime, JSON, Float, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base


class HousingProgram(Base):
    __tablename__ = "housing_programs"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    organization = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    url = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    address = Column(String, nullable=True)
    location = Column(String, nullable=True)          # City, state

    # Eligibility criteria (structured)
    eligibility_criteria = Column(JSON, nullable=True) # {income_limit, family_req, veteran_only, ...}
    program_type = Column(String, nullable=True)       # emergency, transitional, permanent, etc.
    capacity = Column(String, nullable=True)           # "available", "waitlist", "full"
    application_url = Column(String, nullable=True)

    # Search metadata
    relevancy_score = Column(Float, nullable=True)     # Per client — set on search result
    tavily_source = Column(Boolean, default=False)     # Whether sourced from Tavily search
    found_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Linked to client when searched
    searched_for_client_id = Column(String, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)

    applications = relationship("Application", back_populates="program")


class Application(Base):
    __tablename__ = "applications"

    id = Column(String, primary_key=True)
    client_id = Column(String, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    program_id = Column(String, ForeignKey("housing_programs.id", ondelete="CASCADE"), nullable=False)

    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String, default="pending")         # pending, submitted, accepted, rejected, waitlisted
    yutori_job_id = Column(String, nullable=True)
    yutori_status = Column(String, nullable=True)      # queued, running, success, failed
    submission_notes = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)

    client = relationship("Client", back_populates="applications")
    program = relationship("HousingProgram", back_populates="applications")

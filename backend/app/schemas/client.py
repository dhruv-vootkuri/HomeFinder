from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class ClientCreate(BaseModel):
    phone_number: str
    name: Optional[str] = None
    location: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    family_size: Optional[int] = None
    location: Optional[str] = None
    veteran_status: Optional[str] = None
    disability_status: Optional[str] = None
    monthly_income: Optional[float] = None
    employment_status: Optional[str] = None
    current_situation: Optional[str] = None
    length_of_homelessness: Optional[str] = None
    has_children: Optional[str] = None
    citizenship_status: Optional[str] = None
    existing_benefits: Optional[Any] = None
    criminal_history: Optional[str] = None
    health_conditions: Optional[Any] = None
    preferred_location: Optional[str] = None
    has_id: Optional[str] = None
    has_proof_of_income: Optional[str] = None
    has_social_security: Optional[str] = None
    documents_notes: Optional[str] = None
    notes: Optional[str] = None
    f1_ground_truth: Optional[Any] = None
    status: Optional[str] = None


class ClientOut(BaseModel):
    id: str
    phone_number: str
    name: Optional[str]
    location: Optional[str]
    age: Optional[int]
    family_size: Optional[int]
    veteran_status: Optional[str]
    disability_status: Optional[str]
    monthly_income: Optional[float]
    current_situation: Optional[str]
    length_of_homelessness: Optional[str]
    has_children: Optional[str]
    has_id: Optional[str]
    urgency_score: Optional[float]
    emotion_summary: Optional[Any]
    eligibility_scores: Optional[Any]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

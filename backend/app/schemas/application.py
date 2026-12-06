"""
Pydantic schemas for the Application Tracker (Phase 11).

Application statuses form a pipeline:
  Saved → Applied → Screening → Interview → Technical → HR → Offer → Rejected | Withdrawn
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


# ---------------------------------------------------------------------------
# Valid status values
# ---------------------------------------------------------------------------
APPLICATION_STATUSES = [
    "Saved", "Applied", "Screening", "Interview",
    "Technical", "HR", "Offer", "Rejected", "Withdrawn",
]


class ApplicationCreate(BaseModel):
    """Payload for creating a new job application."""
    company: str = Field(..., min_length=1, max_length=255, description="Company name")
    role: str = Field(..., min_length=1, max_length=255, description="Role / job title")
    job_url: Optional[str] = Field(default=None, max_length=500, description="URL of the job posting")
    location: Optional[str] = Field(default=None, max_length=255, description="Job location")
    salary: Optional[str] = Field(default=None, max_length=100, description="Salary range (freeform)")
    status: Optional[str] = Field(default="Applied", description="Current pipeline stage")
    job_id: Optional[int] = Field(default=None, description="ID of an existing analyzed Job record")
    resume_id: Optional[int] = Field(default=None, description="ID of the resume used for this application")
    match_score: Optional[float] = Field(default=0.0, ge=0.0, le=100.0, description="Job / resume match score (0–100)")
    notes: Optional[str] = Field(default=None, description="Freeform notes")
    interview_date: Optional[datetime] = Field(default=None, description="Scheduled interview date/time")


class ApplicationUpdate(BaseModel):
    """Partial update payload — all fields optional."""
    company: Optional[str] = Field(default=None, max_length=255)
    role: Optional[str] = Field(default=None, max_length=255)
    job_url: Optional[str] = Field(default=None, max_length=500)
    location: Optional[str] = Field(default=None, max_length=255)
    salary: Optional[str] = Field(default=None, max_length=100)
    status: Optional[str] = Field(default=None, description="New pipeline stage")
    resume_id: Optional[int] = Field(default=None)
    match_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    notes: Optional[str] = Field(default=None)
    interview_date: Optional[datetime] = Field(default=None)


class ApplicationOut(BaseModel):
    """Full representation of an application returned to the client."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    job_id: Optional[int] = None
    resume_id: Optional[int] = None
    company: str
    role: str
    job_url: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    status: str
    match_score: float
    date_applied: datetime
    interview_date: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ApplicationStats(BaseModel):
    """Funnel metrics across a user's applications."""
    total: int = 0
    saved: int = 0
    applied: int = 0
    screening: int = 0
    interview: int = 0
    technical: int = 0
    hr: int = 0
    offer: int = 0
    rejected: int = 0
    withdrawn: int = 0

    # Conversion rates (percentage)
    applied_to_screening_rate: float = 0.0
    screening_to_interview_rate: float = 0.0
    interview_to_offer_rate: float = 0.0
    overall_success_rate: float = 0.0

    average_match_score: float = 0.0

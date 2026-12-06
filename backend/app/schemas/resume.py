from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ContactInfo(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None

class ResumeBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    target_role: Optional[str] = None
    template_name: Optional[str] = "modern-ats"
    summary: Optional[str] = None
    skills: List[str] = []
    experience_items: List[Dict[str, Any]] = []
    education_items: List[Dict[str, Any]] = []
    project_items: List[Dict[str, Any]] = []
    certifications: List[str] = []
    contact_info: Optional[Dict[str, Any]] = {}

class ResumeCreate(ResumeBase):
    pass

class ResumeUpdate(BaseModel):
    title: Optional[str] = None
    target_role: Optional[str] = None
    template_name: Optional[str] = None
    summary: Optional[str] = None
    skills: Optional[List[str]] = None
    experience_items: Optional[List[Dict[str, Any]]] = None
    education_items: Optional[List[Dict[str, Any]]] = None
    project_items: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[str]] = None
    contact_info: Optional[Dict[str, Any]] = None
    changelog: Optional[str] = None

class ResumeVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    version_number: int
    content: Dict[str, Any]
    changelog: Optional[str]
    ats_score: float
    created_at: datetime

class ResumeOut(ResumeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    ats_score: float
    created_at: datetime
    updated_at: datetime
    versions: List[ResumeVersionOut] = []

class ResumeOptimizeRequest(BaseModel):
    job_description: Optional[str] = None
    job_id: Optional[int] = None
    target_role: Optional[str] = None

class BulletRewriteItem(BaseModel):
    original: str
    suggested: str
    rationale: str
    status_label: str = "SUGGESTED — VERIFY BEFORE USING"

class ResumeOptimizationOut(BaseModel):
    ats_score: float
    previous_score: float
    target_role: Optional[str]
    missing_keywords: List[str]
    matched_keywords: List[str]
    keyword_coverage_pct: float
    weak_bullets_count: int
    bullet_improvements: List[BulletRewriteItem]
    section_quality: Dict[str, str]
    summary_suggestion: Optional[str]
    is_demo_mode: bool

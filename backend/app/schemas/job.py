from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class JobBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    company: str = Field(..., min_length=1, max_length=255)
    location: Optional[str] = "Remote"
    employment_type: Optional[str] = "Full-time"
    url: Optional[str] = None
    salary_info: Optional[str] = None

class JobCreate(JobBase):
    raw_description: str = Field(..., min_length=20)

class JobAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    seniority: Optional[str] = None
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    languages: List[str] = []
    frameworks: List[str] = []
    databases: List[str] = []
    cloud_devops: List[str] = []
    responsibilities: List[str] = []
    experience_requirements: Optional[str] = None
    education_requirements: Optional[str] = None
    certifications: List[str] = []
    soft_skills: List[str] = []
    keywords: List[str] = []
    interview_topics: List[str] = []
    overall_match: float = 0.0
    technical_match: float = 0.0
    experience_match: float = 0.0
    project_match: float = 0.0
    education_match: float = 0.0
    keyword_match: float = 0.0
    match_explanations: Dict[str, Any] = {}
    skill_gaps: List[str] = []
    recommended_project_ideas: List[Dict[str, Any]] = []
    created_at: datetime

class JobOut(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    raw_description: str
    created_at: datetime
    updated_at: datetime
    analysis: Optional[JobAnalysisOut] = None

class JobAnalyzeRequest(BaseModel):
    title: str
    company: str
    raw_description: str
    url: Optional[str] = None
    location: Optional[str] = "Remote"
    employment_type: Optional[str] = "Full-time"

class JobMatchResult(BaseModel):
    job_id: int
    overall_match: float
    technical_match: float
    experience_match: float
    project_match: float
    education_match: float
    keyword_match: float
    matched_skills: List[str]
    missing_skills: List[str]
    explanations: Dict[str, str]
    recommended_projects: List[Dict[str, Any]]

from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime

class SkillBase(BaseModel):
    name: str
    category: Optional[str] = None
    description: Optional[str] = None

class SkillOut(SkillBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    normalized_name: str

class UserSkillCreate(BaseModel):
    skill_name: str
    category: Optional[str] = "General"
    proficiency_level: Optional[str] = "Intermediate"
    years_of_experience: Optional[float] = 1.0

class UserSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    skill_id: int
    skill_name: str
    category: Optional[str]
    proficiency_level: str
    years_of_experience: float
    is_verified: bool

class EducationCreate(BaseModel):
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[str] = None
    description: Optional[str] = None

class EducationOut(EducationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

class ExperienceCreate(BaseModel):
    company: str
    role: str
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool = False
    description: Optional[str] = None
    bullet_points: List[str] = []

class ExperienceOut(ExperienceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

class ProfileBase(BaseModel):
    headline: Optional[str] = None
    current_role: Optional[str] = None
    target_role: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    bio: Optional[str] = None
    career_goals: List[str] = []
    years_of_experience: float = 0.0

class ProfileUpdate(ProfileBase):
    pass

class ProfileOut(ProfileBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    career_readiness_score: float
    ats_readiness_score: float
    interview_readiness_score: float
    skills: List[UserSkillOut] = []
    educations: List[EducationOut] = []
    experiences: List[ExperienceOut] = []
    updated_at: datetime

from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class RecommendedAction(BaseModel):
    id: str
    category: str  # resume, project, job, interview
    title: str
    description: str
    impact: str  # high, medium, low
    action_url: str

class ReadinessMetrics(BaseModel):
    overall_career_score: float
    ats_readiness_score: float
    interview_readiness_score: float
    profile_completeness_pct: float

class ActivitySummary(BaseModel):
    total_skills: int
    total_projects: int
    total_applications: int
    total_resumes: int
    total_interviews: int
    active_applications: int

class DashboardDataOut(BaseModel):
    user_name: str
    target_role: Optional[str] = None
    metrics: ReadinessMetrics
    activity: ActivitySummary
    skills_breakdown: List[Dict[str, Any]] = []
    recent_applications: List[Dict[str, Any]] = []
    recent_projects: List[Dict[str, Any]] = []
    recommended_actions: List[RecommendedAction] = []

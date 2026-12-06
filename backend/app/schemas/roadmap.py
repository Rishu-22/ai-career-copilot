from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class RoadmapMilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    roadmap_id: int
    title: str
    phase_label: str
    order_index: int
    estimated_hours: int
    is_completed: bool
    completed_at: Optional[datetime] = None
    topics: List[str] = []
    action_items: List[Dict[str, Any]] = []
    recommended_projects: List[str] = []
    interview_focus: List[str] = []

class RoadmapMilestoneUpdate(BaseModel):
    title: Optional[str] = None
    topics: Optional[List[str]] = None
    is_completed: Optional[bool] = None
    action_items: Optional[List[Dict[str, Any]]] = None

class RoadmapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    target_role: str
    timeframe_weeks: int
    current_readiness: float
    target_readiness: float
    overview: Optional[str] = None
    status: str
    progress_percentage: float
    created_at: datetime
    updated_at: datetime
    milestones: List[RoadmapMilestoneOut] = []

class GenerateRoadmapRequest(BaseModel):
    target_role: Optional[str] = Field(default=None, description="Target career role (e.g. Senior Backend Engineer, AI Engineer). If omitted, uses profile target_role.")
    timeframe_weeks: int = Field(default=12, ge=4, le=52, description="Target timeframe in weeks")
    focus_areas: Optional[List[str]] = Field(default=[], description="Specific skill or domain focus areas to prioritize")
    job_id: Optional[int] = Field(default=None, description="Optional target job ID to align roadmap directly with real job description requirements")

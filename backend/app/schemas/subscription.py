"""
Pydantic schemas for Phase 13: Subscriptions, Plans & Usage Limits.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    price: float
    currency: str
    interval: str
    usage_limits: Dict[str, Any]
    features: List[str]
    is_active: bool


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    plan_id: int
    status: str
    provider: str
    current_period_start: datetime
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: bool
    plan: Optional[PlanOut] = None


class UsageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    month_year: str
    job_analyses_count: int
    resume_generations_count: int
    project_generations_count: int
    interview_sessions_count: int
    limits: Dict[str, Any] = {}
    plan_name: str = "Free"


class CheckoutSessionRequest(BaseModel):
    plan_slug: str = Field(..., description="Target plan slug, e.g. 'pro' or 'premium'")
    success_url: Optional[str] = None
    cancel_url: Optional[str] = None


class CheckoutSessionResponse(BaseModel):
    checkout_url: str
    session_id: str
    mode: str = "mock"


class UpgradePlanRequest(BaseModel):
    plan_slug: str

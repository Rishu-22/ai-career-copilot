"""
Pydantic schemas for Phase 14: Admin Dashboard.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class AdminUserOut(BaseModel):
    """Summarised user record for admin listing."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    is_admin: bool
    created_at: datetime


class AdminUserUpdateRequest(BaseModel):
    """Partial admin-level user mutation."""
    is_active: Optional[bool] = None
    is_admin: Optional[bool] = None


class SubscriptionBreakdownItem(BaseModel):
    plan_name: str
    count: int


class AdminDashboardStats(BaseModel):
    """System-wide aggregate metrics for the admin overview."""
    total_users: int
    active_users: int
    verified_users: int
    admin_users: int

    # Subscription breakdown
    total_subscriptions: int
    subscription_breakdown: List[SubscriptionBreakdownItem] = []

    # Revenue
    total_revenue: float
    currency: str = "USD"

    # Feature activity (all-time)
    total_jobs_created: int
    total_resumes_created: int
    total_projects_generated: int
    total_interviews_conducted: int
    total_applications_tracked: int
    total_roadmaps_generated: int

    # Recent signups (last 7 days)
    new_users_last_7_days: int

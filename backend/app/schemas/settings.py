"""
Pydantic schemas for Phase 18: User Settings, Security Credentials & GDPR Account Deletion.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, description="New password, minimum 8 characters")


class UserPreferencesUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    theme: Optional[str] = Field(default=None, description="dark, light, or system")
    email_job_alerts: Optional[bool] = None
    email_interview_reminders: Optional[bool] = None
    email_product_updates: Optional[bool] = None
    profile_visibility: Optional[str] = Field(default=None, description="public or private")


class UserSettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    is_admin: bool = False
    created_at: datetime
    updated_at: datetime

    # Profile & Preferences summary
    headline: Optional[str] = None
    current_role: Optional[str] = None
    target_role: Optional[str] = None
    theme: str = "dark"
    email_job_alerts: bool = True
    email_interview_reminders: bool = True
    email_product_updates: bool = True
    profile_visibility: str = "private"


class AccountDeleteRequest(BaseModel):
    password: str = Field(..., min_length=1, description="Account password for confirmation")
    confirmation: str = Field(..., description="Must explicitly type 'DELETE' to confirm irreversible erasure")


class DataExportResponse(BaseModel):
    export_id: str
    export_timestamp: str
    gdpr_notice: str
    user: Dict[str, Any]
    profile: Optional[Dict[str, Any]] = None
    skills: List[Dict[str, Any]] = []
    education: List[Dict[str, Any]] = []
    experience: List[Dict[str, Any]] = []
    resumes: List[Dict[str, Any]] = []
    jobs: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    applications: List[Dict[str, Any]] = []
    interviews: List[Dict[str, Any]] = []
    roadmaps: List[Dict[str, Any]] = []
    notifications: List[Dict[str, Any]] = []

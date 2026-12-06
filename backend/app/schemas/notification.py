"""
Pydantic schemas for Phase 17: Notifications & Transactional Email System.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class NotificationBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)
    notification_type: str = Field(default="info", description="info, success, warning, system")
    link_url: Optional[str] = Field(default=None, max_length=500)


class NotificationCreate(NotificationBase):
    pass


class NotificationOut(NotificationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    is_read: bool
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: List[NotificationOut]
    total: int
    unread_count: int


class EmailSendRequest(BaseModel):
    template: str = Field(..., description="welcome, interview_reminder, application_update, subscription_receipt")
    to_email: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)


class EmailSendResponse(BaseModel):
    success: bool
    template: str
    recipient: str
    subject: str
    message: str

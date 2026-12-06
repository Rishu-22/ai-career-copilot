"""
FastAPI router for Phase 17: Notifications & Transactional Email System.

Endpoints:
  GET    /notifications              - List notifications for authenticated user
  POST   /notifications              - Create an in-app notification
  PUT    /notifications/{id}/read    - Mark specific notification as read
  PUT    /notifications/read-all     - Mark all notifications as read
  DELETE /notifications/{id}         - Delete notification
  POST   /notifications/send-email   - Dispatch templated transactional email
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.audit import Notification
from app.schemas.notification import (
    NotificationCreate,
    NotificationOut,
    NotificationListResponse,
    EmailSendRequest,
    EmailSendResponse,
)
from app.services.notification_service import (
    create_in_app_notification,
    dispatch_templated_email,
)

router = APIRouter(prefix="/notifications", tags=["Notifications & Email"])


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    unread_only: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve notifications for the current user with unread counter."""
    base_query = db.query(Notification).filter(Notification.user_id == current_user.id)
    unread_count = base_query.filter(Notification.is_read == False).count()

    query = base_query
    if unread_only:
        query = query.filter(Notification.is_read == False)

    total = query.count()
    items = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()

    return NotificationListResponse(
        items=items,
        total=total,
        unread_count=unread_count,
    )


@router.post("", response_model=NotificationOut, status_code=status.HTTP_201_CREATED)
def create_notification(
    payload: NotificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new in-app notification for the current user."""
    return create_in_app_notification(
        db=db,
        user_id=current_user.id,
        title=payload.title,
        message=payload.message,
        notification_type=payload.notification_type,
        link_url=payload.link_url,
    )


@router.put("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mark all unread notifications as read for the current user."""
    updated = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .update({"is_read": True})
    )
    db.commit()
    return {"message": f"Marked {updated} notifications as read."}


@router.put("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mark a specific notification as read."""
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification {notification_id} not found."
        )

    n.is_read = True
    db.commit()
    db.refresh(n)
    return n


@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a notification."""
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification {notification_id} not found."
        )

    db.delete(n)
    db.commit()
    return {"message": f"Notification {notification_id} deleted successfully."}


@router.post("/send-email", response_model=EmailSendResponse)
def trigger_email(
    payload: EmailSendRequest,
    current_user: User = Depends(get_current_active_user),
):
    """
    Trigger a transactional email dispatch.
    Defaults to current user's email if not explicitly provided.
    """
    recipient = payload.to_email or current_user.email
    context = {"name": current_user.full_name, **payload.context}

    success, subject, html_content, text_content = dispatch_templated_email(
        to_email=recipient,
        template=payload.template,
        context=context,
    )

    return EmailSendResponse(
        success=success,
        template=payload.template,
        recipient=recipient,
        subject=subject,
        message="Transactional email dispatched successfully.",
    )

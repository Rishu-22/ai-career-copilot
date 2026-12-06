"""
FastAPI router for Phase 14: Admin Dashboard.

All endpoints require admin privileges (is_admin=True via get_current_admin_user).

Endpoints:
  GET    /admin/stats             - System-wide aggregate analytics
  GET    /admin/users             - Paginated user list with optional search
  GET    /admin/users/{user_id}   - Single user detail
  PUT    /admin/users/{user_id}   - Toggle active/admin flags
  DELETE /admin/users/{user_id}   - Hard-delete a user account
  POST   /admin/users/{user_id}/promote   - Promote user to admin
  POST   /admin/users/{user_id}/deactivate - Deactivate a user account
"""

from datetime import datetime, timezone, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_admin_user
from app.models.user import User
from app.models.job import Job
from app.models.resume import Resume
from app.models.project import Project
from app.models.interview import Interview
from app.models.application import Application
from app.models.roadmap import Roadmap
from app.models.subscription import Plan, Subscription, Payment
from app.schemas.admin import (
    AdminDashboardStats,
    AdminUserOut,
    AdminUserUpdateRequest,
    SubscriptionBreakdownItem,
)

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


@router.get("/stats", response_model=AdminDashboardStats)
def get_admin_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Return system-wide aggregate statistics for the admin overview panel."""
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    # SQLite stores naive datetimes — compare without timezone for compatibility
    seven_days_ago_naive = seven_days_ago.replace(tzinfo=None)

    # User counts
    all_users = db.query(User).all()
    total_users = len(all_users)
    active_users = sum(1 for u in all_users if u.is_active)
    verified_users = sum(1 for u in all_users if u.is_verified)
    admin_users = sum(1 for u in all_users if u.is_admin)
    new_users_7d = sum(
        1 for u in all_users
        if u.created_at and (
            u.created_at.replace(tzinfo=None) if u.created_at.tzinfo else u.created_at
        ) >= seven_days_ago_naive
    )

    # Subscription breakdown
    subscriptions = db.query(Subscription).all()
    plan_map: dict = {}
    for sub in subscriptions:
        plan = db.query(Plan).filter(Plan.id == sub.plan_id).first()
        name = plan.name if plan else "Unknown"
        plan_map[name] = plan_map.get(name, 0) + 1

    breakdown = [
        SubscriptionBreakdownItem(plan_name=k, count=v)
        for k, v in plan_map.items()
    ]

    # Revenue (successful payments)
    payments = db.query(Payment).filter(Payment.status == "succeeded").all()
    total_revenue = round(sum(p.amount for p in payments), 2)

    # Feature activity
    return AdminDashboardStats(
        total_users=total_users,
        active_users=active_users,
        verified_users=verified_users,
        admin_users=admin_users,
        total_subscriptions=len(subscriptions),
        subscription_breakdown=breakdown,
        total_revenue=total_revenue,
        currency="USD",
        total_jobs_created=db.query(Job).count(),
        total_resumes_created=db.query(Resume).count(),
        total_projects_generated=db.query(Project).count(),
        total_interviews_conducted=db.query(Interview).count(),
        total_applications_tracked=db.query(Application).count(),
        total_roadmaps_generated=db.query(Roadmap).count(),
        new_users_last_7_days=new_users_7d,
    )


@router.get("/users", response_model=List[AdminUserOut])
def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Privacy guard: Admins cannot view individual user account lists or details."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Admin access to individual user account details is disabled for user privacy.",
    )


@router.get("/users/{user_id}", response_model=AdminUserOut)
def get_user_detail(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Privacy guard: Admins cannot view individual user account details."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Admin access to individual user account details is disabled for user privacy.",
    )


@router.put("/users/{user_id}", response_model=AdminUserOut)
def update_user(
    user_id: int,
    payload: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Toggle a user's is_active or is_admin flag."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User {user_id} not found")

    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.is_admin is not None:
        user.is_admin = payload.is_admin

    db.commit()
    db.refresh(user)
    return user


@router.post("/users/{user_id}/promote", response_model=AdminUserOut)
def promote_to_admin(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Grant admin privileges to a user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User {user_id} not found")
    user.is_admin = True
    db.commit()
    db.refresh(user)
    return user


@router.post("/users/{user_id}/deactivate", response_model=AdminUserOut)
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Deactivate a user account (blocks login without deleting data)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User {user_id} not found")
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admins cannot deactivate their own account"
        )
    user.is_active = False
    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin_user),
):
    """Permanently delete a user and all associated data (cascade)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User {user_id} not found")
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admins cannot delete their own account"
        )
    db.delete(user)
    db.commit()
    return {"message": f"User {user_id} permanently deleted"}

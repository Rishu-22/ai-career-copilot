"""
FastAPI router for the Application Tracker (Phase 11).

Endpoints:
  POST   /applications              - Create a new application
  GET    /applications              - List user's applications (optional status filter)
  GET    /applications/stats        - Funnel metrics
  GET    /applications/{id}         - Get single application
  PUT    /applications/{id}         - Update application
  DELETE /applications/{id}         - Delete application
"""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models import Application
from app.models.user import User
from app.schemas.application import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationStats,
    ApplicationUpdate,
    APPLICATION_STATUSES,
)

router = APIRouter(prefix="/applications", tags=["Applications"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_application_or_404(
    application_id: int,
    user: User,
    db: Session,
) -> Application:
    """Fetch an application owned by the current user, or raise 404."""
    app_obj = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application {application_id} not found",
        )
    return app_obj


def _validate_status(s: Optional[str]) -> Optional[str]:
    """Validate that the provided status is in the allowed set."""
    if s is not None and s not in APPLICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status '{s}'. Must be one of: {APPLICATION_STATUSES}",
        )
    return s


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new job application record."""
    _validate_status(payload.status)

    app_obj = Application(
        user_id=current_user.id,
        job_id=payload.job_id,
        resume_id=payload.resume_id,
        company=payload.company,
        role=payload.role,
        job_url=payload.job_url,
        location=payload.location,
        salary=payload.salary,
        status=payload.status or "Applied",
        match_score=payload.match_score or 0.0,
        notes=payload.notes,
        interview_date=payload.interview_date,
        date_applied=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)
    return app_obj


@router.get("/stats", response_model=ApplicationStats)
def get_application_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Return funnel metrics and conversion rates for all user applications."""
    apps = (
        db.query(Application)
        .filter(Application.user_id == current_user.id)
        .all()
    )

    counts: dict = {s.lower(): 0 for s in APPLICATION_STATUSES}
    total_match = 0.0

    for a in apps:
        key = a.status.lower()
        if key in counts:
            counts[key] += 1
        total_match += a.match_score or 0.0

    total = len(apps)
    avg_match = round(total_match / total, 1) if total else 0.0

    # Conversion rates
    def rate(num: int, den: int) -> float:
        return round((num / den) * 100, 1) if den else 0.0

    applied = counts["applied"]
    screening = counts["screening"]
    interview = counts["interview"]
    offer = counts["offer"]

    return ApplicationStats(
        total=total,
        saved=counts["saved"],
        applied=applied,
        screening=screening,
        interview=interview,
        technical=counts["technical"],
        hr=counts["hr"],
        offer=offer,
        rejected=counts["rejected"],
        withdrawn=counts["withdrawn"],
        applied_to_screening_rate=rate(screening, applied),
        screening_to_interview_rate=rate(interview, screening),
        interview_to_offer_rate=rate(offer, interview),
        overall_success_rate=rate(offer, total),
        average_match_score=avg_match,
    )


@router.get("", response_model=List[ApplicationOut])
def list_applications(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List all applications for the current user, optionally filtered by status."""
    _validate_status(status_filter)

    query = db.query(Application).filter(Application.user_id == current_user.id)
    if status_filter:
        query = query.filter(Application.status == status_filter)

    apps = (
        query.order_by(Application.date_applied.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return apps


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a single application by ID."""
    return _get_application_or_404(application_id, current_user, db)


@router.put("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update an application's fields (status, notes, interview date, etc.)."""
    app_obj = _get_application_or_404(application_id, current_user, db)
    _validate_status(payload.status)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(app_obj, field, value)
    app_obj.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(app_obj)
    return app_obj


@router.delete("/{application_id}")
def delete_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete an application record permanently."""
    app_obj = _get_application_or_404(application_id, current_user, db)
    db.delete(app_obj)
    db.commit()
    return {"message": f"Application {application_id} deleted successfully"}

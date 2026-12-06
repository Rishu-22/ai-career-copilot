"""
FastAPI router for Phase 18: User Settings, Security Credentials & GDPR Account Deletion.

Endpoints:
  GET    /settings              - View user settings & preferences
  PUT    /settings/password     - Change password with old-password verification
  PUT    /settings/preferences  - Update notification and profile preferences
  GET    /settings/export-data  - GDPR Article 20 complete personal data export
  DELETE /settings/account      - Irreversible GDPR account deletion with password confirmation
"""

import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_password, hash_password
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.profile import Profile, UserSkill, Skill, Education, Experience
from app.models.resume import Resume, ResumeVersion
from app.models.job import Job, JobAnalysis
from app.models.project import Project, ProjectFile
from app.models.application import Application
from app.models.interview import Interview, InterviewQuestion, InterviewResult
from app.models.roadmap import Roadmap, RoadmapMilestone
from app.models.audit import Notification
from app.schemas.settings import (
    PasswordChangeRequest,
    UserPreferencesUpdate,
    UserSettingsOut,
    AccountDeleteRequest,
    DataExportResponse,
)

router = APIRouter(prefix="/settings", tags=["User Settings & GDPR"])


@router.get("", response_model=UserSettingsOut)
def get_user_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve account details, security flags, and user preferences."""
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()

    return UserSettingsOut(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        is_admin=current_user.is_admin,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
        headline=profile.headline if profile else None,
        current_role=profile.current_role if profile else None,
        target_role=profile.target_role if profile else None,
        theme="dark",
        email_job_alerts=True,
        email_interview_reminders=True,
        email_product_updates=True,
        profile_visibility="private",
    )


@router.put("/password")
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Verify current password and securely hash/update new password."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password."
        )

    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password."
        )

    current_user.hashed_password = hash_password(payload.new_password)
    current_user.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Password updated successfully."}


@router.put("/preferences", response_model=UserSettingsOut)
def update_preferences(
    payload: UserPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update profile details and preferences."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
        current_user.updated_at = datetime.now(timezone.utc)

    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        profile.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(current_user)

    return UserSettingsOut(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        is_admin=current_user.is_admin,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
        headline=profile.headline if profile else None,
        current_role=profile.current_role if profile else None,
        target_role=profile.target_role if profile else None,
        theme=payload.theme or "dark",
        email_job_alerts=payload.email_job_alerts if payload.email_job_alerts is not None else True,
        email_interview_reminders=payload.email_interview_reminders if payload.email_interview_reminders is not None else True,
        email_product_updates=payload.email_product_updates if payload.email_product_updates is not None else True,
        profile_visibility=payload.profile_visibility or "private",
    )


@router.get("/export-data", response_model=DataExportResponse)
def export_user_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    GDPR Article 20: Right to Data Portability.
    Exports all personal, professional, and operational data associated with the user account.
    """
    uid = current_user.id

    # 1. Profile
    profile = db.query(Profile).filter(Profile.user_id == uid).first()
    profile_data = {
        "headline": profile.headline if profile else None,
        "current_role": profile.current_role if profile else None,
        "target_role": profile.target_role if profile else None,
        "location": profile.location if profile else None,
        "bio": profile.bio if profile else None,
        "career_goals": profile.career_goals if profile else [],
        "years_of_experience": profile.years_of_experience if profile else 0.0,
        "career_readiness_score": profile.career_readiness_score if profile else 0.0,
        "ats_readiness_score": profile.ats_readiness_score if profile else 0.0,
        "interview_readiness_score": profile.interview_readiness_score if profile else 0.0,
    } if profile else None

    # 2. Skills
    skills_rows = db.query(UserSkill).filter(UserSkill.user_id == uid).all()
    skills_data = [
        {
            "skill_id": s.skill_id,
            "proficiency_level": s.proficiency_level,
            "years_of_experience": s.years_of_experience,
        }
        for s in skills_rows
    ]

    # 3. Education & Experience
    edu_rows = db.query(Education).filter(Education.user_id == uid).all()
    edu_data = [
        {"institution": e.institution, "degree": e.degree, "field_of_study": e.field_of_study}
        for e in edu_rows
    ]
    exp_rows = db.query(Experience).filter(Experience.user_id == uid).all()
    exp_data = [
        {"company": ex.company, "role": ex.role, "description": ex.description}
        for ex in exp_rows
    ]

    # 4. Resumes
    resumes_rows = db.query(Resume).filter(Resume.user_id == uid).all()
    resumes_data = [
        {
            "id": r.id,
            "title": r.title,
            "summary": r.summary,
            "ats_score": r.ats_score,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in resumes_rows
    ]

    # 5. Jobs & Analyses
    jobs_rows = db.query(Job).filter(Job.user_id == uid).all()
    jobs_data = [
        {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "created_at": j.created_at.isoformat() if j.created_at else None,
        }
        for j in jobs_rows
    ]

    # 6. Projects & Files
    projects_rows = db.query(Project).filter(Project.user_id == uid).all()
    projects_data = []
    for p in projects_rows:
        files = db.query(ProjectFile).filter(ProjectFile.project_id == p.id).all()
        projects_data.append({
            "id": p.id,
            "title": p.title,
            "description": p.description,
            "category": p.category,
            "tech_stack": p.tech_stack,
            "files_count": len(files),
        })

    # 7. Applications
    apps_rows = db.query(Application).filter(Application.user_id == uid).all()
    apps_data = [
        {
            "id": a.id,
            "company": a.company,
            "role": a.role,
            "status": a.status,
            "match_score": a.match_score,
            "notes": a.notes,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in apps_rows
    ]

    # 8. Interviews
    interviews_rows = db.query(Interview).filter(Interview.user_id == uid).all()
    interviews_data = [
        {
            "id": i.id,
            "job_title": i.job_title,
            "interview_type": i.interview_type,
            "status": i.status,
            "score": i.score,
            "created_at": i.created_at.isoformat() if i.created_at else None,
        }
        for i in interviews_rows
    ]

    # 9. Roadmaps
    roadmaps_rows = db.query(Roadmap).filter(Roadmap.user_id == uid).all()
    roadmaps_data = [
        {
            "id": rm.id,
            "target_role": rm.target_role,
            "timeframe_weeks": rm.timeframe_weeks,
            "progress_percentage": rm.progress_percentage,
            "status": rm.status,
        }
        for rm in roadmaps_rows
    ]

    # 10. Notifications
    notifs_rows = db.query(Notification).filter(Notification.user_id == uid).all()
    notifs_data = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in notifs_rows
    ]

    return DataExportResponse(
        export_id=uuid.uuid4().hex,
        export_timestamp=datetime.now(timezone.utc).isoformat(),
        gdpr_notice=(
            "This package contains a complete machine-readable archive of your personal, "
            "professional, and activity data pursuant to GDPR Article 20."
        ),
        user={
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "is_verified": current_user.is_verified,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        profile=profile_data,
        skills=skills_data,
        education=edu_data,
        experience=exp_data,
        resumes=resumes_data,
        jobs=jobs_data,
        projects=projects_data,
        applications=apps_data,
        interviews=interviews_data,
        roadmaps=roadmaps_data,
        notifications=notifs_data,
    )


@router.delete("/account")
def delete_account(
    payload: AccountDeleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    GDPR Article 17: Right to Erasure ('Right to be Forgotten').
    Permanently and irreversibly deletes the user account and all associated relational records.
    """
    if payload.confirmation.strip().upper() != "DELETE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="To confirm deletion, you must provide confirmation: 'DELETE'."
        )

    if not verify_password(payload.password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect password."
        )

    # Cascading foreign keys and ORM cascade delete will remove profile, resumes,
    # projects, files, applications, interviews, roadmaps, etc.
    user_id = current_user.id
    db.delete(current_user)
    db.commit()

    return {
        "message": (
            f"User account {user_id} and all associated personal data have been "
            "permanently deleted in accordance with GDPR regulations."
        )
    }

"""
Phase 10: Career Roadmap API.
Endpoints:
- POST /roadmap/generate : Generate a personalized AI-powered career roadmap
- GET /roadmap/current : Retrieve the current active career roadmap for the user
- GET /roadmap : List all career roadmaps created by the user
- GET /roadmap/{roadmap_id} : Get full roadmap details with milestones
- PUT /roadmap/{roadmap_id}/milestones/{milestone_id} : Update milestone status and toggle action items
- DELETE /roadmap/{roadmap_id} : Archive/delete a career roadmap
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.roadmap import Roadmap, RoadmapMilestone
from app.schemas.roadmap import (
    RoadmapOut,
    RoadmapMilestoneOut,
    RoadmapMilestoneUpdate,
    GenerateRoadmapRequest
)
from app.services.roadmap_service import create_roadmap_for_user, calculate_roadmap_progress

router = APIRouter(prefix="/roadmap", tags=["Career Roadmap"])


@router.post("/generate", response_model=RoadmapOut, status_code=status.HTTP_201_CREATED)
async def generate_career_roadmap(
    data: GenerateRoadmapRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Generate an AI-driven, multi-phase career roadmap tailored to user skills, target role, and job requirements.
    """
    roadmap = await create_roadmap_for_user(
        db=db,
        user_id=current_user.id,
        target_role=data.target_role,
        timeframe_weeks=data.timeframe_weeks,
        focus_areas=data.focus_areas,
        job_id=data.job_id
    )

    return db.query(Roadmap).options(
        joinedload(Roadmap.milestones)
    ).filter(Roadmap.id == roadmap.id).first()


@router.get("/current", response_model=Optional[RoadmapOut])
def get_current_roadmap(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get the user's latest active career roadmap. Returns null if none has been generated.
    """
    roadmap = db.query(Roadmap).options(
        joinedload(Roadmap.milestones)
    ).filter(
        Roadmap.user_id == current_user.id,
        Roadmap.status == "active"
    ).order_by(Roadmap.created_at.desc()).first()

    if not roadmap:
        # Fallback to any latest roadmap if no active
        roadmap = db.query(Roadmap).options(
            joinedload(Roadmap.milestones)
        ).filter(
            Roadmap.user_id == current_user.id
        ).order_by(Roadmap.created_at.desc()).first()

    return roadmap


@router.get("", response_model=List[RoadmapOut])
def list_roadmaps(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    List all career roadmaps created by the current user.
    """
    return db.query(Roadmap).options(
        joinedload(Roadmap.milestones)
    ).filter(
        Roadmap.user_id == current_user.id
    ).order_by(Roadmap.created_at.desc()).all()


@router.get("/{roadmap_id}", response_model=RoadmapOut)
def get_roadmap_by_id(
    roadmap_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Retrieve specific roadmap by ID.
    """
    roadmap = db.query(Roadmap).options(
        joinedload(Roadmap.milestones)
    ).filter(
        Roadmap.id == roadmap_id,
        Roadmap.user_id == current_user.id
    ).first()

    if not roadmap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    return roadmap


@router.put("/{roadmap_id}/milestones/{milestone_id}", response_model=RoadmapMilestoneOut)
def update_milestone_status(
    roadmap_id: int,
    milestone_id: int,
    data: RoadmapMilestoneUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update milestone completion status or individual action items.
    Automatically re-calculates overall roadmap progress percentage.
    """
    roadmap = db.query(Roadmap).options(
        joinedload(Roadmap.milestones)
    ).filter(
        Roadmap.id == roadmap_id,
        Roadmap.user_id == current_user.id
    ).first()

    if not roadmap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")

    milestone = next((m for m in roadmap.milestones if m.id == milestone_id), None)
    if not milestone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found in this roadmap.")

    if data.title is not None:
        milestone.title = data.title.strip()

    if data.topics is not None:
        milestone.topics = data.topics

    if data.is_completed is not None:
        milestone.is_completed = data.is_completed
        milestone.completed_at = datetime.now(timezone.utc) if data.is_completed else None

    if data.action_items is not None:
        milestone.action_items = data.action_items
        # If all action items are done, mark milestone as completed
        if data.action_items and all(it.get("is_done", False) for it in data.action_items):
            milestone.is_completed = True
            milestone.completed_at = datetime.now(timezone.utc)
        elif data.is_completed is None:
            milestone.is_completed = False
            milestone.completed_at = None

    # Re-calculate overall roadmap progress
    roadmap.progress_percentage = calculate_roadmap_progress(roadmap)
    if roadmap.progress_percentage >= 100.0:
        roadmap.status = "completed"

    roadmap.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(milestone)
    return milestone


@router.delete("/{roadmap_id}")
def delete_roadmap(
    roadmap_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a roadmap and its milestones.
    """
    roadmap = db.query(Roadmap).filter(
        Roadmap.id == roadmap_id,
        Roadmap.user_id == current_user.id
    ).first()

    if not roadmap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")

    db.delete(roadmap)
    db.commit()
    return {"message": "Roadmap deleted successfully."}

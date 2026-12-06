"""
Phase 10: Career Roadmap Service.
Provides business logic for career progression synthesis, milestone tracking, and skill progression calculation.
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session, joinedload
from datetime import datetime, timezone

from app.models.roadmap import Roadmap, RoadmapMilestone
from app.models.profile import Profile, UserSkill, Skill
from app.models.job import Job
from app.services.ai_service import get_ai_provider

def calculate_roadmap_progress(roadmap: Roadmap) -> float:
    """Calculate percentage progress based on completed milestones and action items."""
    if not roadmap.milestones:
        return 0.0
    
    total_weight = 0.0
    completed_weight = 0.0

    for m in roadmap.milestones:
        total_weight += 1.0
        if m.is_completed:
            completed_weight += 1.0
        else:
            # Check individual action item progress
            action_items = m.action_items or []
            if action_items:
                done_items = sum(1 for it in action_items if it.get("is_done", False))
                completed_weight += (done_items / len(action_items)) * 0.8  # partial credit for items

    return round(min(100.0, (completed_weight / max(1.0, total_weight)) * 100.0), 1)


async def create_roadmap_for_user(
    db: Session,
    user_id: int,
    target_role: Optional[str] = None,
    timeframe_weeks: int = 12,
    focus_areas: Optional[List[str]] = None,
    job_id: Optional[int] = None
) -> Roadmap:
    """Orchestrate AI roadmap generation, milestone creation, and persistence."""
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    
    # Resolve role
    effective_role = target_role or (profile.target_role if profile and profile.target_role else "Senior Software Engineer")
    
    # Resolve current skills
    user_skills = db.query(UserSkill).join(Skill).filter(UserSkill.user_id == user_id).all()
    current_skill_names = [us.skill.name for us in user_skills if us.skill]
    
    career_goals = profile.career_goals if profile and profile.career_goals else []
    
    job_context = None
    if job_id:
        job = db.query(Job).filter(Job.id == job_id, Job.user_id == user_id).first()
        if job:
            job_context = f"Job Target: {job.title} at {job.company}. Requirements: {job.description[:400]}"

    ai = get_ai_provider()
    raw_roadmap = await ai.generate_career_roadmap(
        target_role=effective_role,
        timeframe_weeks=timeframe_weeks,
        current_skills=current_skill_names,
        career_goals=career_goals,
        focus_areas=focus_areas or [],
        job_context=job_context
    )

    current_readiness = profile.career_readiness_score if profile else 30.0

    roadmap = Roadmap(
        user_id=user_id,
        target_role=effective_role,
        timeframe_weeks=timeframe_weeks,
        current_readiness=current_readiness,
        target_readiness=100.0,
        overview=raw_roadmap.get("overview", f"Structured career roadmap for {effective_role}"),
        status="active",
        progress_percentage=0.0,
        created_at=datetime.now(timezone.utc)
    )
    db.add(roadmap)
    db.flush()

    milestones_data = raw_roadmap.get("milestones", [])
    for idx, m_data in enumerate(milestones_data):
        milestone = RoadmapMilestone(
            roadmap_id=roadmap.id,
            title=m_data.get("title", f"Phase {idx+1}"),
            phase_label=m_data.get("phase_label", f"Phase {idx+1}"),
            order_index=m_data.get("order_index", idx),
            estimated_hours=m_data.get("estimated_hours", 20),
            is_completed=False,
            topics=m_data.get("topics", []),
            action_items=m_data.get("action_items", []),
            recommended_projects=m_data.get("recommended_projects", []),
            interview_focus=m_data.get("interview_focus", [])
        )
        db.add(milestone)

    db.commit()
    db.refresh(roadmap)
    return roadmap

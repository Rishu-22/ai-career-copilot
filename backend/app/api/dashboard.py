from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.profile import Profile, UserSkill, Education, Experience, Skill
from app.models.project import Project
from app.models.application import Application
from app.models.resume import Resume
from app.models.interview import Interview
from app.schemas.dashboard import DashboardDataOut, ReadinessMetrics, ActivitySummary, RecommendedAction
from app.api.profiles import recalculate_readiness_scores

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("", response_model=DashboardDataOut)
def get_dashboard_data(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    user_id = current_user.id
    
    # Ensure profile exists & update readiness
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile:
        profile = Profile(user_id=user_id)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    recalculate_readiness_scores(profile, db)

    # 1. Fetch live database counts
    skills = db.query(UserSkill).filter(UserSkill.user_id == user_id).all()
    skills_count = len(skills)
    projects = db.query(Project).filter(Project.user_id == user_id).order_by(Project.created_at.desc()).all()
    projects_count = len(projects)
    applications = db.query(Application).filter(Application.user_id == user_id).order_by(Application.created_at.desc()).all()
    applications_count = len(applications)
    active_apps_count = sum(1 for a in applications if a.status not in ["Rejected", "Offer"])
    resumes_count = db.query(Resume).filter(Resume.user_id == user_id).count()
    interviews = db.query(Interview).filter(Interview.user_id == user_id).all()
    interviews_count = len(interviews)
    educations_count = db.query(Education).filter(Education.user_id == user_id).count()
    experiences_count = db.query(Experience).filter(Experience.user_id == user_id).count()

    # 2. Calculate Profile Completeness
    completeness_items = [
        bool(profile.headline),
        bool(profile.target_role),
        bool(profile.bio),
        bool(profile.phone or profile.location),
        bool(profile.linkedin_url or profile.github_url),
        skills_count > 0,
        educations_count > 0,
        experiences_count > 0,
        resumes_count > 0,
        projects_count > 0
    ]
    completeness_pct = round((sum(1 for item in completeness_items if item) / len(completeness_items)) * 100.0, 1)

    # 3. Dynamic Recommended Actions based on actual data
    recommended_actions: List[RecommendedAction] = []
    
    if resumes_count == 0:
        recommended_actions.append(RecommendedAction(
            id="rec_resume_1",
            category="resume",
            title="Create your ATS-optimized Resume",
            description="Build your first ATS-friendly resume to match top tech job postings.",
            impact="high",
            action_url="/resumes"
        ))
    elif profile.ats_readiness_score < 75.0:
        recommended_actions.append(RecommendedAction(
            id="rec_resume_opt",
            category="resume",
            title="Optimize ATS Resume Keywords",
            description="Add high-impact action bullets and targeted technical keywords to boost your ATS score.",
            impact="medium",
            action_url="/resumes"
        ))

    if projects_count == 0:
        recommended_actions.append(RecommendedAction(
            id="rec_proj_1",
            category="project",
            title="Generate a Production Portfolio Project",
            description="Create a full-stack or embedded IoT project with complete architecture, code, and tests to showcase on GitHub.",
            impact="high",
            action_url="/projects"
        ))

    if applications_count == 0:
        recommended_actions.append(RecommendedAction(
            id="rec_app_1",
            category="job",
            title="Analyze a Target Job Description",
            description="Paste a job description to extract skill gaps and compute your compatibility match score.",
            impact="high",
            action_url="/jobs"
        ))

    if interviews_count == 0:
        recommended_actions.append(RecommendedAction(
            id="rec_int_1",
            category="interview",
            title="Complete a Mock Technical Interview",
            description="Practice role-specific technical questions with AI evaluation and timing.",
            impact="medium",
            action_url="/interviews"
        ))

    if skills_count < 5:
        recommended_actions.append(RecommendedAction(
            id="rec_skill_1",
            category="skill",
            title="Add Verified Core Technical Skills",
            description="Add your core frameworks, languages, and tools to power better job matching.",
            impact="medium",
            action_url="/profile"
        ))

    # 4. Formulate skills breakdown by category
    skills_breakdown: List[Dict[str, Any]] = []
    category_counts: Dict[str, int] = {}
    for us in skills:
        skill = db.query(Skill).filter(Skill.id == us.skill_id).first()
        cat = skill.category if skill and skill.category else "General"
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    for cat, count in category_counts.items():
        skills_breakdown.append({"category": cat, "count": count})

    # 5. Formulate recent lists
    recent_applications = [
        {
            "id": app.id,
            "company": app.company,
            "role": app.role,
            "status": app.status,
            "match_score": app.match_score,
            "date_applied": app.date_applied.strftime("%Y-%m-%d") if app.date_applied else None
        }
        for app in applications[:5]
    ]

    recent_projects = [
        {
            "id": p.id,
            "title": p.title,
            "category": p.category,
            "difficulty": p.difficulty,
            "validation_status": p.validation_status,
            "created_at": p.created_at.strftime("%Y-%m-%d") if p.created_at else None
        }
        for p in projects[:5]
    ]

    return DashboardDataOut(
        user_name=current_user.full_name,
        target_role=profile.target_role,
        metrics=ReadinessMetrics(
            overall_career_score=profile.career_readiness_score,
            ats_readiness_score=profile.ats_readiness_score,
            interview_readiness_score=profile.interview_readiness_score,
            profile_completeness_pct=completeness_pct
        ),
        activity=ActivitySummary(
            total_skills=skills_count,
            total_projects=projects_count,
            total_applications=applications_count,
            total_resumes=resumes_count,
            total_interviews=interviews_count,
            active_applications=active_apps_count
        ),
        skills_breakdown=skills_breakdown,
        recent_applications=recent_applications,
        recent_projects=recent_projects,
        recommended_actions=recommended_actions
    )

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timezone
from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.profile import Profile, UserSkill, Skill
from app.models.project import Project
from app.models.resume import Resume
from app.models.subscription import Usage
from app.models.job import Job, JobAnalysis
from app.schemas.job import JobCreate, JobOut, JobAnalysisOut, JobAnalyzeRequest, JobMatchResult
from app.services.ai_service import get_ai_provider

router = APIRouter(prefix="/jobs", tags=["Jobs & Skill Gap Analysis"])

def increment_user_job_usage(user_id: int, db: Session):
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    usage = db.query(Usage).filter(Usage.user_id == user_id, Usage.month_year == current_month).first()
    if not usage:
        usage = Usage(user_id=user_id, month_year=current_month, job_analyses_count=1)
        db.add(usage)
    else:
        usage.job_analyses_count += 1
    db.commit()

@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(data: JobCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    job = Job(
        user_id=current_user.id,
        title=data.title.strip(),
        company=data.company.strip(),
        location=data.location,
        employment_type=data.employment_type,
        raw_description=data.raw_description.strip(),
        url=data.url,
        salary_info=data.salary_info
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

@router.post("/analyze", response_model=JobAnalysisOut)
async def analyze_job(data: JobAnalyzeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    if not data.raw_description or len(data.raw_description.strip()) < 15:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job description is too short. Please provide a detailed job posting."
        )

    # 1. Store or find job
    job = Job(
        user_id=current_user.id,
        title=data.title.strip(),
        company=data.company.strip(),
        location=data.location,
        employment_type=data.employment_type,
        raw_description=data.raw_description.strip(),
        url=data.url
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # 2. Query user skills & profile
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    profile_dict = {
        "years_of_experience": profile.years_of_experience if profile else 1.0,
        "target_role": profile.target_role if profile else data.title,
        "bio": profile.bio if profile else ""
    }

    user_skills_records = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    user_skill_names = []
    for us in user_skills_records:
        skill = db.query(Skill).filter(Skill.id == us.skill_id).first()
        if skill:
            user_skill_names.append(skill.name)

    # 3. Call AI Service Provider
    ai = get_ai_provider()
    extraction = await ai.analyze_job(
        title=job.title,
        company=job.company,
        description=job.raw_description
    )

    # 4. Run Matching Engine
    matching = await ai.match_job_profile(
        job_analysis=extraction,
        profile=profile_dict,
        user_skills=user_skill_names
    )

    # 5. Store JobAnalysis relational record
    analysis = JobAnalysis(
        job_id=job.id,
        user_id=current_user.id,
        seniority=extraction.get("seniority", "Mid-Level"),
        required_skills=extraction.get("required_skills", []),
        preferred_skills=extraction.get("preferred_skills", []),
        languages=extraction.get("languages", []),
        frameworks=extraction.get("frameworks", []),
        databases=extraction.get("databases", []),
        cloud_devops=extraction.get("cloud_devops", []),
        responsibilities=extraction.get("responsibilities", []),
        experience_requirements=extraction.get("experience_requirements", "3+ years"),
        education_requirements=extraction.get("education_requirements", "BS in CS or equivalent"),
        certifications=extraction.get("certifications", []),
        soft_skills=extraction.get("soft_skills", []),
        keywords=extraction.get("keywords", []),
        interview_topics=extraction.get("interview_topics", []),
        overall_match=matching.get("overall_match", 0.0),
        technical_match=matching.get("technical_match", 0.0),
        experience_match=matching.get("experience_match", 0.0),
        project_match=matching.get("project_match", 0.0),
        education_match=matching.get("education_match", 0.0),
        keyword_match=matching.get("keyword_match", 0.0),
        match_explanations=matching.get("match_explanations", {}),
        skill_gaps=matching.get("skill_gaps", []),
        recommended_project_ideas=matching.get("recommended_project_ideas", [])
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    # 6. Increment Usage Counter
    increment_user_job_usage(current_user.id, db)

    return analysis

@router.get("", response_model=List[JobOut])
def get_user_jobs(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    jobs = db.query(Job).filter(Job.user_id == current_user.id).order_by(Job.created_at.desc()).all()
    return jobs

@router.get("/{job_id}", response_model=JobOut)
def get_job_by_id(job_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found")
    return job

@router.post("/{job_id}/match", response_model=JobMatchResult)
async def remtach_job(job_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job or not job.analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job or analysis record not found")
    
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    profile_dict = {
        "years_of_experience": profile.years_of_experience if profile else 1.0,
        "target_role": profile.target_role if profile else job.title,
        "bio": profile.bio if profile else ""
    }

    user_skills_records = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    user_skill_names = [
        db.query(Skill).filter(Skill.id == us.skill_id).first().name
        for us in user_skills_records
        if db.query(Skill).filter(Skill.id == us.skill_id).first()
    ]

    ai = get_ai_provider()
    matching = await ai.match_job_profile(
        job_analysis={
            "required_skills": job.analysis.required_skills,
            "preferred_skills": job.analysis.preferred_skills,
            "keywords": job.analysis.keywords
        },
        profile=profile_dict,
        user_skills=user_skill_names
    )

    # Update stored analysis record with recalculated scores
    job.analysis.overall_match = matching["overall_match"]
    job.analysis.technical_match = matching["technical_match"]
    job.analysis.experience_match = matching["experience_match"]
    job.analysis.project_match = matching["project_match"]
    job.analysis.education_match = matching["education_match"]
    job.analysis.keyword_match = matching["keyword_match"]
    job.analysis.match_explanations = matching["match_explanations"]
    job.analysis.skill_gaps = matching["skill_gaps"]
    job.analysis.recommended_project_ideas = matching["recommended_project_ideas"]
    db.commit()

    return JobMatchResult(
        job_id=job.id,
        overall_match=matching["overall_match"],
        technical_match=matching["technical_match"],
        experience_match=matching["experience_match"],
        project_match=matching["project_match"],
        education_match=matching["education_match"],
        keyword_match=matching["keyword_match"],
        matched_skills=matching["matched_skills"],
        missing_skills=matching["skill_gaps"],
        explanations=matching["match_explanations"],
        recommended_projects=matching["recommended_project_ideas"]
    )

@router.delete("/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found")
    db.delete(job)
    db.commit()
    return {"message": "Job posting and analysis deleted successfully"}

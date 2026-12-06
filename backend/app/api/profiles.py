from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.profile import Profile, Skill, UserSkill, Education, Experience
from app.schemas.profile import (
    ProfileOut, ProfileUpdate, UserSkillCreate, UserSkillOut,
    EducationCreate, EducationOut, ExperienceCreate, ExperienceOut
)

router = APIRouter(prefix="/profiles", tags=["Profile"])

def recalculate_readiness_scores(profile: Profile, db: Session):
    """Dynamically recalculate readiness scores based on real database records"""
    user_id = profile.user_id
    skills_count = db.query(UserSkill).filter(UserSkill.user_id == user_id).count()
    edu_count = db.query(Education).filter(Education.user_id == user_id).count()
    exp_count = db.query(Experience).filter(Experience.user_id == user_id).count()
    
    # Calculate weighted career readiness score
    skill_score = min(40.0, skills_count * 8.0)
    exp_score = min(35.0, exp_count * 15.0 + (profile.years_of_experience or 0) * 3.0)
    edu_score = min(25.0, edu_count * 15.0)
    
    profile.career_readiness_score = round(skill_score + exp_score + edu_score, 1)
    
    # Calculate ATS readiness based on profile completeness and bullets
    has_bio = 15.0 if profile.bio and len(profile.bio) > 30 else 5.0
    has_contact = 15.0 if (profile.linkedin_url or profile.github_url) and profile.phone else 5.0
    has_target = 10.0 if profile.target_role else 0.0
    ats_base = min(60.0, skills_count * 6.0 + exp_count * 10.0)
    profile.ats_readiness_score = round(min(100.0, has_bio + has_contact + has_target + ats_base), 1)

    # Calculate interview readiness
    profile.interview_readiness_score = round(min(100.0, (profile.career_readiness_score * 0.7) + (skills_count * 3.0)), 1)
    db.commit()

@router.get("/me", response_model=ProfileOut)
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    recalculate_readiness_scores(profile, db)
    
    # Retrieve relational records
    user_skills = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    skills_out = []
    for us in user_skills:
        skill = db.query(Skill).filter(Skill.id == us.skill_id).first()
        skills_out.append({
            "id": us.id,
            "skill_id": us.skill_id,
            "skill_name": skill.name if skill else "Unknown",
            "category": skill.category if skill else "General",
            "proficiency_level": us.proficiency_level,
            "years_of_experience": us.years_of_experience,
            "is_verified": us.is_verified
        })

    educations = db.query(Education).filter(Education.user_id == current_user.id).all()
    experiences = db.query(Experience).filter(Experience.user_id == current_user.id).all()

    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "headline": profile.headline,
        "current_role": profile.current_role,
        "target_role": profile.target_role,
        "phone": profile.phone,
        "location": profile.location,
        "linkedin_url": profile.linkedin_url,
        "github_url": profile.github_url,
        "portfolio_url": profile.portfolio_url,
        "bio": profile.bio,
        "career_goals": profile.career_goals or [],
        "years_of_experience": profile.years_of_experience,
        "career_readiness_score": profile.career_readiness_score,
        "ats_readiness_score": profile.ats_readiness_score,
        "interview_readiness_score": profile.interview_readiness_score,
        "skills": skills_out,
        "educations": educations,
        "experiences": experiences,
        "updated_at": profile.updated_at
    }

@router.put("/me", response_model=ProfileOut)
def update_my_profile(data: ProfileUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
    
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(profile, key, val)
    
    db.commit()
    return get_my_profile(db=db, current_user=current_user)

@router.post("/skills", response_model=UserSkillOut)
def add_user_skill(data: UserSkillCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    normalized = data.skill_name.strip().lower()
    skill = db.query(Skill).filter(Skill.normalized_name == normalized).first()
    if not skill:
        skill = Skill(
            name=data.skill_name.strip(),
            normalized_name=normalized,
            category=data.category or "General"
        )
        db.add(skill)
        db.commit()
        db.refresh(skill)

    user_skill = db.query(UserSkill).filter(
        UserSkill.user_id == current_user.id,
        UserSkill.skill_id == skill.id
    ).first()

    if user_skill:
        user_skill.proficiency_level = data.proficiency_level or user_skill.proficiency_level
        user_skill.years_of_experience = data.years_of_experience or user_skill.years_of_experience
    else:
        user_skill = UserSkill(
            user_id=current_user.id,
            skill_id=skill.id,
            proficiency_level=data.proficiency_level or "Intermediate",
            years_of_experience=data.years_of_experience or 1.0
        )
        db.add(user_skill)
    
    db.commit()
    db.refresh(user_skill)

    # Recalculate profile score
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        recalculate_readiness_scores(profile, db)

    return {
        "id": user_skill.id,
        "skill_id": skill.id,
        "skill_name": skill.name,
        "category": skill.category,
        "proficiency_level": user_skill.proficiency_level,
        "years_of_experience": user_skill.years_of_experience,
        "is_verified": user_skill.is_verified
    }

@router.delete("/skills/{skill_id}")
def delete_user_skill(skill_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    user_skill = db.query(UserSkill).filter(
        UserSkill.user_id == current_user.id,
        UserSkill.id == skill_id
    ).first()
    if not user_skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill record not found")
    
    db.delete(user_skill)
    db.commit()
    
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        recalculate_readiness_scores(profile, db)

    return {"message": "Skill removed successfully"}

@router.post("/education", response_model=EducationOut)
def add_education(data: EducationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    edu = Education(
        user_id=current_user.id,
        **data.model_dump()
    )
    db.add(edu)
    db.commit()
    db.refresh(edu)

    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        recalculate_readiness_scores(profile, db)

    return edu

@router.delete("/education/{edu_id}")
def delete_education(edu_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    edu = db.query(Education).filter(
        Education.id == edu_id,
        Education.user_id == current_user.id
    ).first()
    if not edu:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Education record not found")
    db.delete(edu)
    db.commit()

    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        recalculate_readiness_scores(profile, db)

    return {"message": "Education entry removed"}

@router.post("/experience", response_model=ExperienceOut)
def add_experience(data: ExperienceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    exp = Experience(
        user_id=current_user.id,
        **data.model_dump()
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)

    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        recalculate_readiness_scores(profile, db)

    return exp

@router.delete("/experience/{exp_id}")
def delete_experience(exp_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    exp = db.query(Experience).filter(
        Experience.id == exp_id,
        Experience.user_id == current_user.id
    ).first()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience record not found")
    db.delete(exp)
    db.commit()

    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        recalculate_readiness_scores(profile, db)

    return {"message": "Experience entry removed"}

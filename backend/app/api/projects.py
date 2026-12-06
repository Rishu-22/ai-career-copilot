"""
Phase 4 & Phase 5: Projects API.
Phase 4:
- GET /projects/recommendations : Recommend projects tailored to user's profile and skill gaps
- GET /projects/library : Browse curated project library catalog across domains

Phase 5:
- POST /projects/generate : AI-driven full project code generation & multi-tier validation
- GET /projects : List user's generated projects
- GET /projects/{project_id} : Get project details with file tree
- GET /projects/{project_id}/files/{file_id} : Read individual file content
- PUT /projects/{project_id}/files/{file_id} : Edit and save file content (bumps project version)
- POST /projects/{project_id}/validate : Re-run multi-tier validation engine
- DELETE /projects/{project_id} : Delete project and associated files

Phase 7:
- POST /projects/{project_id}/add-to-resume : Export project resume bullets into user's active resume
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime, timezone
import re

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.profile import Profile, UserSkill, Skill
from app.models.job import JobAnalysis
from app.models.project import Project, ProjectFile, ProjectVersion
from app.models.resume import Resume, ResumeVersion
from app.models.subscription import Usage
from app.schemas.project import (
    ProjectLibraryItem,
    ProjectGenerateRequest,
    ProjectOut,
    ProjectFileOut,
    ProjectFileUpdate,
    ProjectValidationReport
)
from app.services.project_recommender import (
    recommend_projects_for_skill_gaps,
    get_curated_project_library
)
from app.services.project_validator import validate_project
from app.services.ai_service import get_ai_provider

router = APIRouter(prefix="/projects", tags=["Projects"])


def increment_user_project_usage(user_id: int, db: Session):
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    usage = db.query(Usage).filter(Usage.user_id == user_id, Usage.month_year == current_month).first()
    if not usage:
        usage = Usage(user_id=user_id, month_year=current_month, project_generations_count=1)
        db.add(usage)
    else:
        usage.project_generations_count += 1
    db.commit()


# ============================================================================
# PHASE 4: Library & Recommendations
# ============================================================================

@router.get("/library", response_model=List[ProjectLibraryItem])
def get_project_library(
    category: Optional[str] = Query(None, description="Filter by domain category"),
    difficulty: Optional[str] = Query(None, description="Filter by difficulty level"),
    search: Optional[str] = Query(None, description="Keyword search in title or tech stack"),
    current_user: User = Depends(get_current_active_user)
):
    """
    Retrieve curated portfolio project catalog across domains (Web, AI/ML, IoT, Cloud, etc.).
    """
    items = get_curated_project_library(category=category, difficulty=difficulty, search=search)
    return items


@router.get("/recommendations")
def get_project_recommendations(
    job_analysis_id: Optional[int] = Query(None, description="Optional target job analysis to bridge specific gaps"),
    limit: int = Query(4, ge=1, le=10),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Generates tailored project recommendations based on the user's career profile,
    skills, and detected skill gaps from recent job analyses.
    """
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    
    user_skills_records = db.query(UserSkill).filter(UserSkill.user_id == current_user.id).all()
    user_skill_names = []
    for us in user_skills_records:
        skill = db.query(Skill).filter(Skill.id == us.skill_id).first()
        if skill:
            user_skill_names.append(skill.name)

    skill_gaps = []
    if job_analysis_id:
        analysis = db.query(JobAnalysis).filter(
            JobAnalysis.id == job_analysis_id,
            JobAnalysis.user_id == current_user.id
        ).first()
        if analysis and analysis.skill_gaps:
            skill_gaps = analysis.skill_gaps
    else:
        recent_analysis = db.query(JobAnalysis).filter(
            JobAnalysis.user_id == current_user.id
        ).order_by(JobAnalysis.created_at.desc()).first()
        if recent_analysis and recent_analysis.skill_gaps:
            skill_gaps = recent_analysis.skill_gaps

    if not skill_gaps:
        default_target = profile.target_role.lower() if profile and profile.target_role else "backend"
        if "iot" in default_target or "embedded" in default_target:
            skill_gaps = ["ESP32", "FreeRTOS", "MQTT"]
        elif "ai" in default_target or "data" in default_target:
            skill_gaps = ["Vector Databases", "LangChain", "FastAPI"]
        else:
            skill_gaps = ["Redis", "Docker", "FastAPI", "Celery"]

    recommendations = recommend_projects_for_skill_gaps(
        skill_gaps=skill_gaps,
        user_skills=user_skill_names,
        target_role=profile.target_role if profile else None,
        limit=limit
    )

    return {
        "user_id": current_user.id,
        "target_role": profile.target_role if profile else "Software Engineer",
        "analyzed_skill_gaps": skill_gaps,
        "recommendations": recommendations,
        "total_recommendations": len(recommendations)
    }


# ============================================================================
# PHASE 5: AI Project Generation & Validation Engine
# ============================================================================

@router.post("/generate", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def generate_project(
    data: ProjectGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Generate a full-stack or embedded software project with coherent architecture,
    functional source files, tests, documentation, and automated validation.
    """
    ai = get_ai_provider()
    
    # Generate project via AI provider
    if data.is_iot:
        from app.services.iot_engine import generate_iot_project_specs
        gen_result = generate_iot_project_specs(
            title=data.title.strip(),
            description=data.description.strip(),
            target_skills=data.target_skills,
            hardware_target=data.hardware_target
        )
    else:
        gen_result = await ai.generate_project(
            title=data.title.strip(),
            description=data.description.strip(),
            target_skills=data.target_skills,
            category=data.category,
            is_iot=False
        )

    # Run multi-tier validation engine on generated files
    files_payload = gen_result.get("files", [])
    validation_report = validate_project(files_payload, gen_result.get("tech_stack", []))

    # Slug generation
    raw_slug = re.sub(r'[^a-zA-Z0-9_\-]', '-', gen_result.get("slug", data.title).lower())
    clean_slug = re.sub(r'-+', '-', raw_slug).strip('-')

    project = Project(
        user_id=current_user.id,
        title=gen_result.get("title", data.title),
        slug=clean_slug,
        tagline=gen_result.get("tagline"),
        description=gen_result.get("description", data.description),
        category=gen_result.get("category", data.category),
        difficulty=gen_result.get("difficulty", data.difficulty),
        estimated_hours=gen_result.get("estimated_hours", 20),
        tech_stack=gen_result.get("tech_stack", data.target_skills),
        architecture_overview=gen_result.get("architecture_overview"),
        features=gen_result.get("features", []),
        is_iot=gen_result.get("is_iot", data.is_iot),
        hardware_components=gen_result.get("hardware_components", []),
        pin_configuration=gen_result.get("pin_configuration", []),
        wiring_table=gen_result.get("wiring_table", []),
        circuit_diagram_ascii=gen_result.get("circuit_diagram_ascii"),
        simulation_notes=gen_result.get("simulation_notes"),
        resume_bullets=gen_result.get("resume_bullets", []),
        interview_talking_points=gen_result.get("interview_talking_points", []),
        interview_qa=gen_result.get("interview_qa", []),
        validation_status=validation_report.get("status", "VALIDATED"),
        validation_report=validation_report
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # Persist Project Files
    for file_info in files_payload:
        p_file = ProjectFile(
            project_id=project.id,
            file_path=file_info.get("file_path", "unknown"),
            content=file_info.get("content", ""),
            language=file_info.get("language", "text"),
            is_entrypoint=file_info.get("is_entrypoint", False)
        )
        db.add(p_file)

    # Create Initial Version Record
    v1 = ProjectVersion(
        project_id=project.id,
        version_number=1,
        changelog="Initial AI code generation with architectural scaffolding and validation."
    )
    db.add(v1)
    db.commit()

    # Track usage
    increment_user_project_usage(current_user.id, db)

    # Eagerly load files and return
    full_project = db.query(Project).options(joinedload(Project.files)).filter(Project.id == project.id).first()
    return full_project


@router.get("", response_model=List[ProjectOut])
def get_user_projects(
    category: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    List all generated projects belonging to the current authenticated user.
    """
    query = db.query(Project).options(joinedload(Project.files)).filter(Project.user_id == current_user.id)
    if category:
        query = query.filter(Project.category.ilike(f"%{category}%"))
    projects = query.order_by(Project.created_at.desc()).offset(skip).limit(limit).all()
    return projects


@router.get("/{project_id}", response_model=ProjectOut)
def get_project_by_id(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get single project details along with its complete file tree.
    """
    project = db.query(Project).options(joinedload(Project.files)).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found or unauthorized access."
        )
    return project


@router.get("/{project_id}/files/{file_id}", response_model=ProjectFileOut)
def get_project_file_content(
    project_id: int,
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get file metadata and code content for a specific project file.
    """
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    p_file = db.query(ProjectFile).filter(ProjectFile.id == file_id, ProjectFile.project_id == project_id).first()
    if not p_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found in project.")

    return p_file


@router.put("/{project_id}/files/{file_id}", response_model=ProjectFileOut)
def update_project_file_content(
    project_id: int,
    file_id: int,
    data: ProjectFileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update project file content and automatically increment project version snapshot.
    """
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    p_file = db.query(ProjectFile).filter(ProjectFile.id == file_id, ProjectFile.project_id == project_id).first()
    if not p_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    p_file.content = data.content
    p_file.updated_at = datetime.now(timezone.utc)
    project.updated_at = datetime.now(timezone.utc)

    # Determine latest version number
    latest_version = db.query(ProjectVersion).filter(
        ProjectVersion.project_id == project_id
    ).order_by(ProjectVersion.version_number.desc()).first()
    next_version = (latest_version.version_number + 1) if latest_version else 2

    new_v = ProjectVersion(
        project_id=project_id,
        version_number=next_version,
        changelog=f"Modified file '{p_file.file_path}'"
    )
    db.add(new_v)
    db.commit()
    db.refresh(p_file)

    return p_file


@router.post("/{project_id}/validate", response_model=ProjectValidationReport)
def validate_existing_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Re-run the multi-tier project validation engine across all current project files.
    """
    project = db.query(Project).options(joinedload(Project.files)).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    files_list = [
        {
            "file_path": f.file_path,
            "content": f.content,
            "language": f.language,
            "is_entrypoint": f.is_entrypoint
        }
        for f in project.files
    ]

    report = validate_project(files_list, project.tech_stack)
    project.validation_status = report["status"]
    project.validation_report = report
    db.commit()

    return report



# ============================================================================
# PHASE 7: Project → Resume Integration
# ============================================================================

@router.post("/{project_id}/add-to-resume")
def add_project_to_resume(
    project_id: int,
    resume_id: Optional[int] = Query(None, description="Target resume ID. If omitted, uses user's most recent resume."),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Export a generated project's resume bullets into the user's active resume.

    - Finds the target resume (by resume_id or most recent).
    - Appends a structured project entry to the resume's project_items JSON array.
    - Creates a ResumeVersion snapshot of the state before the change for audit/undo.
    - Returns a confirmation payload with the updated resume metadata.
    """
    # Verify project ownership
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    # Resolve the target resume
    if resume_id:
        resume = db.query(Resume).filter(
            Resume.id == resume_id,
            Resume.user_id == current_user.id
        ).first()
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resume {resume_id} not found for current user."
            )
    else:
        resume = db.query(Resume).filter(
            Resume.user_id == current_user.id
        ).order_by(Resume.updated_at.desc()).first()
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No resume found. Please create a resume first."
            )

    # Snapshot the current resume state as a new version (for undo / audit trail)
    current_items = resume.project_items or []
    snapshot_content = {
        "summary": resume.summary,
        "skills": resume.skills or [],
        "experience_items": resume.experience_items or [],
        "education_items": resume.education_items or [],
        "project_items": current_items,
        "certifications": resume.certifications or [],
    }
    latest_version = db.query(ResumeVersion).filter(
        ResumeVersion.resume_id == resume.id
    ).order_by(ResumeVersion.version_number.desc()).first()
    next_version_number = (latest_version.version_number + 1) if latest_version else 1

    version_snapshot = ResumeVersion(
        resume_id=resume.id,
        version_number=next_version_number,
        content=snapshot_content,
        changelog=f"Added project '{project.title}' via Project Studio",
        ats_score=resume.ats_score
    )
    db.add(version_snapshot)

    # Check for duplicates — don't add the same project twice
    already_added = any(
        (item.get("title") == project.title or item.get("project_id") == project.id)
        for item in current_items
        if isinstance(item, dict)
    )
    if already_added:
        db.rollback()
        return {
            "message": f"Project '{project.title}' is already in resume '{resume.title}'.",
            "resume_id": resume.id,
            "resume_title": resume.title,
            "added": False
        }

    # Build a structured project entry for the resume's project_items
    new_project_entry = {
        "project_id": project.id,
        "title": project.title,
        "tech_stack": project.tech_stack or [],
        "bullets": project.resume_bullets or [],
        "category": project.category,
        "difficulty": project.difficulty,
        "tagline": project.tagline or ""
    }

    updated_items = list(current_items) + [new_project_entry]
    resume.project_items = updated_items
    resume.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(resume)

    return {
        "message": f"Project '{project.title}' successfully added to resume '{resume.title}'.",
        "resume_id": resume.id,
        "resume_title": resume.title,
        "project_items_count": len(resume.project_items),
        "bullets_added": len(project.resume_bullets or []),
        "version_created": next_version_number,
        "added": True
    }


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a generated project and all its associated files and version records.
    """
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    db.delete(project)
    db.commit()
    return {"message": "Project and all associated files deleted successfully."}

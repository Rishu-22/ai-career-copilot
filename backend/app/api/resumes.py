from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Response
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timezone
from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.resume import Resume, ResumeVersion
from app.models.job import Job
from app.models.subscription import Usage
from app.schemas.resume import (
    ResumeCreate, ResumeUpdate, ResumeOut, ResumeOptimizationOut,
    ResumeOptimizeRequest, ResumeVersionOut
)
from app.services.resume_parser import parse_uploaded_resume
from app.services.ats_scorer import score_ats_resume, format_resume_as_plain_text
from app.services.ai_service import get_ai_provider

router = APIRouter(prefix="/resumes", tags=["ATS Resume Builder & Analyzer"])

def increment_resume_usage(user_id: int, db: Session):
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    usage = db.query(Usage).filter(Usage.user_id == user_id, Usage.month_year == current_month).first()
    if not usage:
        usage = Usage(user_id=user_id, month_year=current_month, resume_generations_count=1)
        db.add(usage)
    else:
        usage.resume_generations_count += 1
    db.commit()

@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def create_resume(data: ResumeCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    scoring = score_ats_resume(data.model_dump())
    ats_score = scoring["ats_score"]

    resume = Resume(
        user_id=current_user.id,
        title=data.title.strip(),
        target_role=data.target_role,
        template_name=data.template_name or "modern-ats",
        summary=data.summary,
        ats_score=ats_score,
        skills=data.skills,
        experience_items=data.experience_items,
        education_items=data.education_items,
        project_items=data.project_items,
        certifications=data.certifications,
        contact_info=data.contact_info or {}
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    # Create initial version
    version = ResumeVersion(
        resume_id=resume.id,
        version_number=1,
        content=data.model_dump(),
        changelog="Initial Creation",
        ats_score=ats_score
    )
    db.add(version)
    db.commit()
    db.refresh(resume)

    return resume

@router.get("", response_model=List[ResumeOut])
def get_user_resumes(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.created_at.desc()).all()
    return resumes

@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    return resume

@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume(resume_id: int, data: ResumeUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    dump = data.model_dump(exclude_unset=True)
    changelog = dump.pop("changelog", "Manual updates")

    for k, v in dump.items():
        setattr(resume, k, v)

    # Recalculate ATS Score
    current_state = {
        "title": resume.title,
        "summary": resume.summary,
        "skills": resume.skills,
        "experience_items": resume.experience_items,
        "education_items": resume.education_items,
        "project_items": resume.project_items,
        "contact_info": resume.contact_info
    }
    scoring = score_ats_resume(current_state)
    resume.ats_score = scoring["ats_score"]

    # Increment Version
    last_version = db.query(ResumeVersion).filter(ResumeVersion.resume_id == resume.id).order_by(ResumeVersion.version_number.desc()).first()
    new_version_num = (last_version.version_number + 1) if last_version else 1

    version = ResumeVersion(
        resume_id=resume.id,
        version_number=new_version_num,
        content=current_state,
        changelog=changelog,
        ats_score=resume.ats_score
    )
    db.add(version)
    db.commit()
    db.refresh(resume)

    return resume

@router.post("/upload", response_model=ResumeOut)
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    parsed = await parse_uploaded_resume(file)
    scoring = score_ats_resume(parsed)
    ats_score = scoring["ats_score"]

    filename = parsed.get("filename", "Imported Resume")
    title = f"{filename.rsplit('.', 1)[0]} (ATS Parsed)"

    resume = Resume(
        user_id=current_user.id,
        title=title,
        target_role=None,
        template_name="modern-ats",
        summary=parsed.get("summary"),
        ats_score=ats_score,
        skills=parsed.get("skills", []),
        experience_items=parsed.get("experience_items", []),
        education_items=parsed.get("education_items", []),
        project_items=parsed.get("project_items", []),
        certifications=parsed.get("certifications", []),
        contact_info=parsed.get("contact_info", {})
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    version = ResumeVersion(
        resume_id=resume.id,
        version_number=1,
        content=parsed,
        changelog="Parsed from uploaded document",
        ats_score=ats_score
    )
    db.add(version)
    db.commit()
    db.refresh(resume)

    increment_resume_usage(current_user.id, db)
    return resume

@router.post("/{resume_id}/optimize", response_model=ResumeOptimizationOut)
async def optimize_resume(
    resume_id: int,
    data: ResumeOptimizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    job_text = data.job_description or ""
    if data.job_id:
        job = db.query(Job).filter(Job.id == data.job_id).first()
        if job:
            job_text = job.raw_description

    ai = get_ai_provider()
    resume_content = {
        "title": resume.title,
        "summary": resume.summary,
        "skills": resume.skills,
        "bullet_points": [
            b for exp in (resume.experience_items or [])
            for b in (exp.get("bullets") or exp.get("bullet_points") or [])
        ]
    }

    ai_opt = await ai.optimize_resume(
        resume_content=resume_content,
        job_description=job_text,
        target_role=data.target_role or resume.target_role
    )

    # Run deterministic ATS scoring with extracted keywords
    ats_calc = score_ats_resume(
        resume_data={
            "summary": resume.summary,
            "skills": resume.skills,
            "experience_items": resume.experience_items,
            "education_items": resume.education_items,
            "project_items": resume.project_items,
            "contact_info": resume.contact_info
        },
        job_keywords=ai_opt.get("missing_keywords", []) + ["Python", "FastAPI", "Docker", "PostgreSQL", "AWS"]
    )

    previous_score = resume.ats_score
    new_ats_score = max(previous_score, ats_calc["ats_score"])
    resume.ats_score = new_ats_score
    db.commit()

    increment_resume_usage(current_user.id, db)

    return ResumeOptimizationOut(
        ats_score=new_ats_score,
        previous_score=previous_score,
        target_role=data.target_role or resume.target_role,
        missing_keywords=ats_calc["missing_keywords"],
        matched_keywords=ats_calc["matched_keywords"],
        keyword_coverage_pct=ats_calc["keyword_coverage_pct"],
        weak_bullets_count=ats_calc["weak_bullets_count"],
        bullet_improvements=ats_calc["bullet_improvements"],
        section_quality=ats_calc["section_quality"],
        summary_suggestion=ai_opt.get("summary_suggestion"),
        is_demo_mode=ai.is_demo
    )

@router.get("/{resume_id}/export/{export_format}")
def export_resume(
    resume_id: int,
    export_format: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    resume_dict = {
        "title": resume.title,
        "summary": resume.summary,
        "skills": resume.skills,
        "experience_items": resume.experience_items,
        "education_items": resume.education_items,
        "project_items": resume.project_items,
        "contact_info": resume.contact_info
    }

    plain_text = format_resume_as_plain_text(resume_dict)

    if export_format == "txt":
        return Response(content=plain_text, media_type="text/plain", headers={
            "Content-Disposition": f"attachment; filename=\"{resume.title}.txt\""
        })
    elif export_format == "markdown":
        md_text = f"# {resume.title}\n\n```text\n{plain_text}\n```"
        return Response(content=md_text, media_type="text/markdown", headers={
            "Content-Disposition": f"attachment; filename=\"{resume.title}.md\""
        })
    elif export_format in ["html", "pdf"]:
        html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{resume.title}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; max-width: 800px; margin: 40px auto; color: #111; padding: 0 20px; }}
    h1 {{ font-size: 24px; margin-bottom: 4px; }}
    .contact {{ font-size: 13px; color: #555; margin-bottom: 16px; border-bottom: 1px solid #ddd; padding-bottom: 8px; }}
    h2 {{ font-size: 16px; border-bottom: 1px solid #eee; margin-top: 20px; text-transform: uppercase; letter-spacing: 0.5px; color: #222; }}
    ul {{ margin-top: 4px; padding-left: 20px; }}
    li {{ margin-bottom: 4px; font-size: 14px; }}
    .item-header {{ display: flex; justify-content: space-between; font-weight: bold; font-size: 14px; }}
  </style>
</head>
<body>
  <pre style="white-space: pre-wrap; font-family: inherit;">{plain_text}</pre>
</body>
</html>"""
        return Response(content=html_content, media_type="text/html", headers={
            "Content-Disposition": f"attachment; filename=\"{resume.title}.html\""
        })
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported export format. Use txt, markdown, or html.")

@router.delete("/{resume_id}")
def delete_resume(resume_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted successfully"}

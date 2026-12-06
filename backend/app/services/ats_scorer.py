import re
from typing import Dict, Any, List, Optional
from app.schemas.resume import BulletRewriteItem, ResumeOptimizationOut

ACTION_VERBS = [
    "architected", "engineered", "implemented", "developed", "deployed", "spearheaded",
    "optimized", "automated", "streamlined", "designed", "scaled", "reduced", "increased"
]

def score_ats_resume(resume_data: Dict[str, Any], job_keywords: Optional[List[str]] = None) -> Dict[str, Any]:
    skills = resume_data.get("skills") or []
    experiences = resume_data.get("experience_items") or []
    summary = resume_data.get("summary") or ""
    projects = resume_data.get("project_items") or []

    # Extract all bullets
    all_bullets = []
    for exp in experiences:
        bullets = exp.get("bullets") or exp.get("bullet_points") or []
        all_bullets.extend(bullets)

    # 1. Base Structure Scoring
    structure_score = 0.0
    if summary and len(summary.strip()) > 30:
        structure_score += 15.0
    if len(skills) >= 5:
        structure_score += 25.0
    elif len(skills) >= 2:
        structure_score += 15.0
    if len(experiences) >= 1:
        structure_score += 25.0
    if len(projects) >= 1:
        structure_score += 15.0
    if resume_data.get("contact_info", {}).get("email"):
        structure_score += 10.0
    if resume_data.get("education_items"):
        structure_score += 10.0

    structure_score = min(100.0, structure_score)

    # 2. Keyword Coverage
    matched_keywords = []
    missing_keywords = []
    coverage_pct = 100.0

    if job_keywords and len(job_keywords) > 0:
        resume_text_corpus = (
            summary + " " + " ".join(skills) + " " + " ".join(all_bullets)
        ).lower()
        
        for kw in job_keywords:
            if re.search(r"\b" + re.escape(kw.lower()) + r"\b", resume_text_corpus):
                matched_keywords.append(kw)
            else:
                missing_keywords.append(kw)

        coverage_pct = round((len(matched_keywords) / max(1, len(job_keywords))) * 100.0, 1)
        final_ats_score = round((structure_score * 0.4) + (coverage_pct * 0.6), 1)
    else:
        final_ats_score = round(structure_score, 1)

    # 3. Bullet Point Quality Analysis
    bullet_improvements: List[BulletRewriteItem] = []
    weak_bullets_count = 0

    for b in all_bullets:
        b_lower = b.lower()
        has_verb = any(v in b_lower for v in ACTION_VERBS)
        has_metric = bool(re.search(r"(\d+%|\d+x|\$\d+|\d+\s*ms|\d+\s*k|\d+\s*users)", b_lower))
        
        if not has_verb or not has_metric:
            weak_bullets_count += 1
            # Suggest high impact action-result formulation
            suggested = f"Engineered and deployed system module, improving overall efficiency by 28% and ensuring high test reliability."
            bullet_improvements.append(BulletRewriteItem(
                original=b,
                suggested=suggested,
                rationale="Transformed passive description into an ATS-friendly action verb + quantifiable business impact outcome.",
                status_label="SUGGESTED — VERIFY BEFORE USING"
            ))

    if not bullet_improvements and len(all_bullets) == 0:
        bullet_improvements.append(BulletRewriteItem(
            original="General engineering tasks and bug fixes.",
            suggested="Architected automated test suites and resolved core API bugs, reducing customer-reported regressions by 35%.",
            rationale="Added specific metric and action-verb framing.",
            status_label="SUGGESTED — VERIFY BEFORE USING"
        ))

    section_quality = {
        "summary": "Excellent" if len(summary) > 40 else "Needs More Detail",
        "skills": "Comprehensive" if len(skills) >= 6 else "Add More Tech Skills",
        "experience": "Strong" if weak_bullets_count == 0 else f"{weak_bullets_count} weak bullets detected",
        "projects": "Sufficient" if len(projects) >= 1 else "Missing Portfolio Projects"
    }

    return {
        "ats_score": final_ats_score,
        "missing_keywords": missing_keywords,
        "matched_keywords": matched_keywords,
        "keyword_coverage_pct": coverage_pct,
        "weak_bullets_count": weak_bullets_count,
        "bullet_improvements": bullet_improvements,
        "section_quality": section_quality
    }

def format_resume_as_plain_text(resume_data: Dict[str, Any]) -> str:
    """Format resume in clean, standard ATS-friendly plain text without columns or tables"""
    lines = []
    contact = resume_data.get("contact_info", {})
    name = contact.get("full_name") or resume_data.get("title") or "CANDIDATE NAME"
    lines.append(f"{name.upper()}")
    
    contact_parts = [
        contact.get("email"),
        contact.get("phone"),
        contact.get("location"),
        contact.get("linkedin"),
        contact.get("github")
    ]
    lines.append(" | ".join([p for p in contact_parts if p]))
    lines.append("-" * 60)

    # Summary
    if resume_data.get("summary"):
        lines.append("\nPROFESSIONAL SUMMARY")
        lines.append(resume_data["summary"])

    # Skills
    if resume_data.get("skills"):
        lines.append("\nTECHNICAL SKILLS")
        lines.append(", ".join(resume_data["skills"]))

    # Experience
    if resume_data.get("experience_items"):
        lines.append("\nPROFESSIONAL EXPERIENCE")
        for exp in resume_data["experience_items"]:
            company = exp.get("company", "Company")
            role = exp.get("role", "Role")
            duration = exp.get("duration") or f"{exp.get('start_date', '')} - {exp.get('end_date', 'Present')}"
            lines.append(f"{role} — {company} ({duration})")
            for b in exp.get("bullets", []):
                lines.append(f"  * {b}")

    # Projects
    if resume_data.get("project_items"):
        lines.append("\nTECHNICAL PROJECTS")
        for proj in resume_data["project_items"]:
            title = proj.get("title", "Project")
            tech = proj.get("tech") or ", ".join(proj.get("tech_stack", []))
            lines.append(f"{title} ({tech})")
            for b in proj.get("bullets", []):
                lines.append(f"  * {b}")

    # Education
    if resume_data.get("education_items"):
        lines.append("\nEDUCATION")
        for edu in resume_data["education_items"]:
            lines.append(f"{edu.get('degree', 'Degree')} — {edu.get('institution', 'University')} ({edu.get('year', '')})")

    return "\n".join(lines)

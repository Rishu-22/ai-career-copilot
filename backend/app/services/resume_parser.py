import io
import re
from typing import Dict, Any, List
from fastapi import HTTPException, UploadFile, status

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

def parse_pdf_bytes(data: bytes) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        text_parts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
        return "\n".join(text_parts).strip()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed or unreadable PDF document: {str(e)}"
        )

def parse_docx_bytes(data: bytes) -> str:
    try:
        import docx
        doc = docx.Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs).strip()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed or unreadable DOCX document: {str(e)}"
        )

def extract_structured_resume_from_text(raw_text: str) -> Dict[str, Any]:
    if not raw_text or len(raw_text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document appears empty or contains no parseable text."
        )

    lines = [line.strip() for line in raw_text.split("\n") if line.strip()]

    # Heuristic Contact Info
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", raw_text)
    phone_match = re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", raw_text)
    linkedin_match = re.search(r"linkedin\.com/in/[\w-]+", raw_text)
    github_match = re.search(r"github\.com/[\w-]+", raw_text)

    # Heuristic Skills extraction
    skills_pool = [
        "Python", "JavaScript", "TypeScript", "Go", "Java", "C++", "C#", "Rust",
        "React", "Next.js", "Vue", "Angular", "Node.js", "FastAPI", "Django", "Flask",
        "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "DynamoDB",
        "Docker", "Kubernetes", "AWS", "GCP", "Azure", "CI/CD", "Terraform",
        "Git", "REST APIs", "GraphQL", "Microservices", "System Design", "Linux",
        "ESP32", "Arduino", "Embedded C", "IoT", "Sensors", "I2C", "SPI"
    ]
    detected_skills = []
    text_lower = raw_text.lower()
    for skill in skills_pool:
        if re.search(r"\b" + re.escape(skill.lower()) + r"\b", text_lower):
            detected_skills.append(skill)

    # Experience Bullets
    bullets = []
    for line in lines:
        if line.startswith(("-", "•", "*", "—")) or re.match(r"^\d+\.", line):
            clean_bullet = re.sub(r"^[-•*—\d.]+\s*", "", line)
            if len(clean_bullet) > 15:
                bullets.append(clean_bullet)

    # Summary
    summary = lines[1] if len(lines) > 1 and len(lines[1]) > 40 else (lines[0] if len(lines[0]) > 40 else "Results-driven engineering professional with proven software development and delivery track record.")

    experience_items = []
    if bullets:
        experience_items.append({
            "company": "Professional Experience",
            "role": "Software Engineer",
            "duration": "2022 - Present",
            "bullets": bullets[:6]
        })

    return {
        "raw_text": raw_text,
        "contact_info": {
            "full_name": lines[0] if lines else "Applicant",
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0) if phone_match else "",
            "location": "Remote / On-Site",
            "linkedin": f"https://{linkedin_match.group(0)}" if linkedin_match else "",
            "github": f"https://{github_match.group(0)}" if github_match else ""
        },
        "summary": summary,
        "skills": detected_skills or ["Python", "Git", "REST APIs"],
        "experience_items": experience_items,
        "education_items": [
            {
                "institution": "University / Institute",
                "degree": "Bachelor of Science in Computer Science or Related Field",
                "year": "2019 - 2023"
            }
        ],
        "project_items": [],
        "certifications": []
    }

async def parse_uploaded_resume(file: UploadFile) -> Dict[str, Any]:
    filename = file.filename or ""
    filename_lower = filename.lower()

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds maximum allowable limit of 10 MB."
        )

    if filename_lower.endswith(".pdf"):
        raw_text = parse_pdf_bytes(content)
    elif filename_lower.endswith(".docx"):
        raw_text = parse_docx_bytes(content)
    elif filename_lower.endswith(".txt"):
        try:
            raw_text = content.decode("utf-8")
        except UnicodeDecodeError:
            raw_text = content.decode("latin-1")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a PDF, DOCX, or plain text resume."
        )

    structured = extract_structured_resume_from_text(raw_text)
    structured["filename"] = filename
    return structured

import io
import pytest

def test_resume_lifecycle_and_ats_optimization(client):
    # 1. Register candidate
    reg = client.post("/api/v1/auth/register", json={
        "email": "resume.builder@example.com",
        "full_name": "Taylor Developer",
        "password": "Password123!"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Test Empty Resume Upload Validation (should return 400)
    empty_file = io.BytesIO(b"")
    empty_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("empty.txt", empty_file, "text/plain")},
        headers=headers
    )
    assert empty_res.status_code == 400

    # 3. Test Malformed Document (unsupported format)
    malformed_file = io.BytesIO(b"some random bytes")
    malformed_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("corrupt.xyz", malformed_file, "application/octet-stream")},
        headers=headers
    )
    assert malformed_res.status_code == 400

    # 4. Upload and Parse valid Text Resume
    valid_resume_content = b"""Taylor Developer
taylor@example.com | (555) 234-5678 | San Francisco, CA | linkedin.com/in/taylordev

PROFESSIONAL SUMMARY
Experienced full-stack developer with 4 years building scalable web backends with Python, FastAPI, and PostgreSQL.

SKILLS
Python, FastAPI, PostgreSQL, Docker, Redis, React, TypeScript, Git

EXPERIENCE
Software Engineer - Acme Corp (2022 - Present)
- Developed REST APIs and background workers
- Fixed database queries and managed deployments
- Implemented frontend features in React

EDUCATION
BS in Computer Science - State University (2018 - 2022)
"""
    upload_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("taylor_resume.txt", io.BytesIO(valid_resume_content), "text/plain")},
        headers=headers
    )
    assert upload_res.status_code == 200
    resume = upload_res.json()
    assert resume["ats_score"] > 0
    assert "Python" in resume["skills"]
    assert "FastAPI" in resume["skills"]
    resume_id = resume["id"]

    # 5. Edit Resume (Adding Projects & Education, triggering new version)
    update_res = client.put(f"/api/v1/resumes/{resume_id}", json={
        "title": "Taylor Developer - Staff Engineer Edition",
        "target_role": "Staff Platform Engineer",
        "project_items": [
            {
                "title": "High-Throughput Telemetry Hub",
                "tech": "FastAPI, Docker, PostgreSQL",
                "bullets": ["Processed 50M events daily", "Maintained 99.99% uptime"]
            }
        ],
        "changelog": "Added Staff-level telemetry project"
    }, headers=headers)
    assert update_res.status_code == 200
    updated_resume = update_res.json()
    assert len(updated_resume["versions"]) >= 2
    assert updated_resume["title"] == "Taylor Developer - Staff Engineer Edition"

    # 6. Optimize Resume Against Job Description
    target_job_text = """
    We need a Staff Platform Engineer with deep expertise in Docker, Kubernetes, Python, and AWS.
    Experience architecting microservices and reducing system latency is required.
    """
    optimize_res = client.post(f"/api/v1/resumes/{resume_id}/optimize", json={
        "job_description": target_job_text,
        "target_role": "Staff Platform Engineer"
    }, headers=headers)
    assert optimize_res.status_code == 200
    opt_data = optimize_res.json()
    assert "ats_score" in opt_data
    assert "bullet_improvements" in opt_data
    assert len(opt_data["bullet_improvements"]) > 0
    # Verify strict safety disclaimer label
    assert all(b["status_label"] == "SUGGESTED \u2014 VERIFY BEFORE USING" for b in opt_data["bullet_improvements"])

    # 7. Export Resume (Plain text format)
    export_txt = client.get(f"/api/v1/resumes/{resume_id}/export/txt", headers=headers)
    assert export_txt.status_code == 200
    assert "TAYLOR DEVELOPER" in export_txt.text
    assert "TECHNICAL SKILLS" in export_txt.text

    # 8. Export Resume (Markdown format)
    export_md = client.get(f"/api/v1/resumes/{resume_id}/export/markdown", headers=headers)
    assert export_md.status_code == 200
    assert "# Taylor Developer" in export_md.text

    # 9. Export Resume (HTML format)
    export_html = client.get(f"/api/v1/resumes/{resume_id}/export/html", headers=headers)
    assert export_html.status_code == 200
    assert "<!DOCTYPE html>" in export_html.text

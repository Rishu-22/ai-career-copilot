import pytest

def test_job_analysis_and_matching_flow(client):
    # 1. Register candidate and add skills
    reg = client.post("/api/v1/auth/register", json={
        "email": "engineer.lead@example.com",
        "full_name": "Jordan Lead",
        "password": "Password123!"
    })
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Add existing skills: Python, React
    client.post("/api/v1/profiles/skills", json={"skill_name": "Python", "category": "Backend", "proficiency_level": "Expert"}, headers=headers)
    client.post("/api/v1/profiles/skills", json={"skill_name": "React", "category": "Frontend", "proficiency_level": "Intermediate"}, headers=headers)

    # 2. Test Invalid Input (description too short)
    invalid_res = client.post("/api/v1/jobs/analyze", json={
        "title": "Backend Dev",
        "company": "Tech Corp",
        "raw_description": "too short"
    }, headers=headers)
    assert invalid_res.status_code == 400

    # 3. Analyze Job with rich tech requirements
    job_payload = {
        "title": "Senior Cloud Platform Engineer",
        "company": "ScaleAI Networks",
        "location": "Remote",
        "employment_type": "Full-time",
        "raw_description": """
        We are seeking a Senior Cloud Platform Engineer to architect high-throughput microservices.
        Requirements:
        - 4+ years of professional backend engineering
        - Expertise in Python and FastAPI
        - Production experience with Docker and PostgreSQL
        - Cloud infrastructure on AWS with CI/CD
        - Frontend collaboration with React is a plus
        Responsibilities include architecting resilient event streams, driving observability, and automating cloud deployments.
        """
    }

    analyze_res = client.post("/api/v1/jobs/analyze", json=job_payload, headers=headers)
    assert analyze_res.status_code == 200
    analysis = analyze_res.json()

    # Verify AI Extracted elements
    assert "required_skills" in analysis
    assert len(analysis["required_skills"]) > 0
    assert "Python" in analysis["required_skills"] or "FastAPI" in analysis["required_skills"]
    assert "seniority" in analysis
    assert analysis["seniority"] == "Senior"

    # Verify Match Engine calculation
    assert "overall_match" in analysis
    assert analysis["overall_match"] > 0
    assert "technical_match" in analysis
    assert "skill_gaps" in analysis
    assert len(analysis["skill_gaps"]) > 0
    # Jordan has Python & React, so FastAPI / Docker / PostgreSQL / AWS should be identified as gaps
    assert "match_explanations" in analysis
    assert "technical" in analysis["match_explanations"]

    # Verify recommended project ideas to close the gaps
    assert len(analysis["recommended_project_ideas"]) > 0

    # 4. List user jobs
    jobs_list = client.get("/api/v1/jobs", headers=headers)
    assert jobs_list.status_code == 200
    assert len(jobs_list.json()) >= 1

    job_id = jobs_list.json()[0]["id"]

    # 5. Get job by ID
    job_detail = client.get(f"/api/v1/jobs/{job_id}", headers=headers)
    assert job_detail.status_code == 200
    assert job_detail.json()["title"] == "Senior Cloud Platform Engineer"
    assert job_detail.json()["analysis"] is not None

    # 6. Re-match after candidate adds a missing skill
    client.post("/api/v1/profiles/skills", json={"skill_name": "Docker", "category": "Cloud", "proficiency_level": "Intermediate"}, headers=headers)
    
    rematch_res = client.post(f"/api/v1/jobs/{job_id}/match", headers=headers)
    assert rematch_res.status_code == 200
    rematch_data = rematch_res.json()
    assert "Docker" in rematch_data["matched_skills"]
    assert rematch_data["overall_match"] >= analysis["overall_match"]

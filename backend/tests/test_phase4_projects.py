import pytest
from fastapi.testclient import TestClient

def test_phase4_project_recommendations_and_library(client: TestClient):
    # 1. Register test user
    reg_res = client.post("/api/v1/auth/register", json={
        "email": "phase4_engineer@example.com",
        "password": "SecurePassword123!",
        "full_name": "Phase Four Engineer"
    })
    assert reg_res.status_code == 201
    token = reg_res.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # 2. Add profile & initial skills (Python, PostgreSQL)
    prof_res = client.put("/api/v1/profiles/me", json={
        "target_role": "Senior Distributed Systems Engineer",
        "years_of_experience": 3.0,
        "bio": "Backend engineer specializing in Python microservices."
    }, headers=auth_headers)
    assert prof_res.status_code == 200

    client.post("/api/v1/profiles/skills", json={
        "name": "Python",
        "category": "Language",
        "proficiency": "Expert",
        "years_experience": 3.0
    }, headers=auth_headers)

    client.post("/api/v1/profiles/skills", json={
        "name": "PostgreSQL",
        "category": "Database",
        "proficiency": "Intermediate",
        "years_experience": 2.0
    }, headers=auth_headers)

    # 3. Test GET /projects/library
    lib_res = client.get("/api/v1/projects/library", headers=auth_headers)
    assert lib_res.status_code == 200
    catalog = lib_res.json()
    assert len(catalog) >= 6
    assert any(item["category"] == "Backend" for item in catalog)
    assert any(item["is_iot"] is True for item in catalog)

    # Filter library by category
    iot_lib_res = client.get("/api/v1/projects/library?category=Embedded", headers=auth_headers)
    assert iot_lib_res.status_code == 200
    iot_catalog = iot_lib_res.json()
    assert len(iot_catalog) >= 1
    assert all("embedded" in item["category"].lower() or "iot" in item["category"].lower() for item in iot_catalog)

    # 4. Test GET /projects/recommendations before any job analysis (using profile defaults)
    rec_res = client.get("/api/v1/projects/recommendations", headers=auth_headers)
    assert rec_res.status_code == 200
    rec_data = rec_res.json()
    assert "recommendations" in rec_data
    assert len(rec_data["recommendations"]) > 0
    top_rec = rec_data["recommendations"][0]
    assert "title" in top_rec
    assert "bridge_score" in top_rec
    assert "skills_covered" in top_rec

    # 5. Ingest and analyze a job with specific skill gaps (e.g., Redis, Celery, Docker, Kubernetes)
    job_res = client.post("/api/v1/jobs/analyze", json={
        "title": "Staff Infrastructure Engineer",
        "company": "ScaleCloud Systems",
        "location": "Remote",
        "raw_description": """
        We need a Staff Infrastructure Engineer to design scalable pipelines.
        Requirements:
        - Deep experience with Redis and Celery for background processing
        - Production Docker containerization and Kubernetes orchestration
        - Python async programming with FastAPI
        - Experience with MQTT telemetry or edge IoT nodes is a plus
        """
    }, headers=auth_headers)
    assert job_res.status_code == 200
    job_analysis = job_res.json()
    assert len(job_analysis["skill_gaps"]) > 0

    # Verify that the job's recommended_project_ideas now populated via the new engine
    assert len(job_analysis["recommended_project_ideas"]) > 0
    job_proj_rec = job_analysis["recommended_project_ideas"][0]
    assert "title" in job_proj_rec
    assert "skills_covered" in job_proj_rec

    # 6. Test GET /projects/recommendations explicitly targeting the job analysis
    targeted_rec_res = client.get(
        f"/api/v1/projects/recommendations?job_analysis_id={job_analysis['id']}",
        headers=auth_headers
    )
    assert targeted_rec_res.status_code == 200
    targeted_data = targeted_rec_res.json()
    assert len(targeted_data["recommendations"]) > 0
    # Top recommendation should have a positive bridge score targeting missing skills
    assert targeted_data["recommendations"][0]["bridge_score"] > 0

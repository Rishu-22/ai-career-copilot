import pytest

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "AI Career Copilot"

def test_registration_and_login_flow(client):
    # 1. Register new user
    reg_payload = {
        "email": "sarah.connor@example.com",
        "full_name": "Sarah Connor",
        "password": "SecurePassword123!"
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == "sarah.connor@example.com"
    token = reg_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Login
    login_payload = {
        "email": "sarah.connor@example.com",
        "password": "SecurePassword123!"
    }
    login_res = client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

    # 3. Test Protected Route (/auth/me)
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "sarah.connor@example.com"

    # 4. Test Protected Route without token
    unauth_res = client.get("/api/v1/auth/me")
    assert unauth_res.status_code == 401

    # 5. Logout endpoint
    logout_res = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_res.status_code == 200

def test_profile_and_readiness_scoring(client):
    # Register candidate
    reg_payload = {
        "email": "dev.candidate@example.com",
        "full_name": "Alex Tech",
        "password": "SecretPassword999!"
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Retrieve Initial Profile
    prof_res = client.get("/api/v1/profiles/me", headers=headers)
    assert prof_res.status_code == 200
    prof_data = prof_res.json()
    assert prof_data["headline"] == "Aspiring Tech Professional"

    # Update Profile
    update_payload = {
        "headline": "Senior Full Stack Cloud Engineer",
        "target_role": "Staff Platform Engineer",
        "phone": "+1-555-0199",
        "location": "San Francisco, CA",
        "linkedin_url": "https://linkedin.com/in/alextech",
        "github_url": "https://github.com/alextech",
        "bio": "Experienced architect with deep passion for distributed scalable backends and modern AI platforms.",
        "years_of_experience": 5.0
    }
    update_res = client.put("/api/v1/profiles/me", json=update_payload, headers=headers)
    assert update_res.status_code == 200
    updated_data = update_res.json()
    assert updated_data["target_role"] == "Staff Platform Engineer"

    # Add Skills
    skill_1 = client.post("/api/v1/profiles/skills", json={"skill_name": "Python", "category": "Backend", "proficiency_level": "Expert", "years_of_experience": 5.0}, headers=headers)
    assert skill_1.status_code == 200
    skill_2 = client.post("/api/v1/profiles/skills", json={"skill_name": "FastAPI", "category": "Backend", "proficiency_level": "Advanced", "years_of_experience": 3.0}, headers=headers)
    assert skill_2.status_code == 200

    # Add Experience
    exp_res = client.post("/api/v1/profiles/experience", json={
        "company": "Acme Cloud Corp",
        "role": "Senior Backend Developer",
        "location": "Remote",
        "start_date": "2022-01",
        "end_date": "2025-06",
        "is_current": False,
        "description": "Architected low-latency microservices.",
        "bullet_points": ["Reduced latency by 45%", "Managed 100k daily requests"]
    }, headers=headers)
    assert exp_res.status_code == 200

    # Add Education
    edu_res = client.post("/api/v1/profiles/education", json={
        "institution": "Stanford University",
        "degree": "B.S. in Computer Science",
        "start_date": "2018",
        "end_date": "2022"
    }, headers=headers)
    assert edu_res.status_code == 200

    # Verify Dashboard Data with dynamic database calculations
    dash_res = client.get("/api/v1/dashboard", headers=headers)
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    assert dash_data["user_name"] == "Alex Tech"
    assert dash_data["target_role"] == "Staff Platform Engineer"
    assert dash_data["activity"]["total_skills"] >= 2
    assert dash_data["activity"]["total_projects"] == 0
    # Check that recommended actions are present dynamically
    assert len(dash_data["recommended_actions"]) > 0
    assert any(a["category"] == "resume" for a in dash_data["recommended_actions"])
    assert any(a["category"] == "project" for a in dash_data["recommended_actions"])

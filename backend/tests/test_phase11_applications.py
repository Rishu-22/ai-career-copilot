"""
Phase 11 Test Suite — Application Tracker.

Tests:
1. Create application without a linked job → 201, all fields returned.
2. Create application linked to a saved job → 201, job_id populated.
3. List applications → 200, returns list containing both created applications.
4. Filter applications by status → only matching records returned.
5. Update application: stage Applied → Interviewing, add notes.
6. Get single application → 200, updated fields reflected.
7. Application stats / funnel metrics → correct totals and rates.
8. Delete application → 200; subsequent GET → 404.
"""

import time
import pytest


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    ts = int(time.time() * 1000)
    email = f"phase11_{ts}@test.com"
    password = "Phase11Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Eleven User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_app(client, token: str, **overrides) -> dict:
    """Helper to create an application with sensible defaults."""
    payload = {
        "company": "Acme Corp",
        "role": "Senior Backend Engineer",
        "status": "Applied",
        "job_url": "https://acme.com/jobs/123",
        "location": "Remote",
        "salary": "$150,000–$180,000",
        "match_score": 82.5,
        "notes": "Referred by a friend",
    }
    payload.update(overrides)
    res = client.post("/api/v1/applications", json=payload, headers=_auth(token))
    assert res.status_code == 201, f"Create failed: {res.text}"
    return res.json()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_create_application_no_job(client):
    """Create an application without a linked job record."""
    token = _register_and_login(client)
    app = _create_app(client, token, company="Globex Inc", role="ML Engineer")

    assert app["company"] == "Globex Inc"
    assert app["role"] == "ML Engineer"
    assert app["status"] == "Applied"
    assert app["match_score"] == 82.5
    assert app["job_id"] is None
    assert "id" in app
    assert "created_at" in app


def test_create_application_with_saved_job(client):
    """Create an application linked to an existing saved job."""
    token = _register_and_login(client)

    # First create a job so we have a valid job_id
    job_res = client.post("/api/v1/jobs", json={
        "title": "Staff Engineer",
        "company": "TechCo",
        "raw_description": "We need a staff engineer with Python and Kubernetes skills for cloud infrastructure.",
    }, headers=_auth(token))
    assert job_res.status_code == 201, f"Job creation failed: {job_res.text}"
    job_id = job_res.json()["id"]

    # Create application linked to that job
    app = _create_app(client, token, company="TechCo", role="Staff Engineer", job_id=job_id)

    assert app["job_id"] == job_id
    assert app["company"] == "TechCo"


def test_list_applications(client):
    """List returns all applications belonging to the current user."""
    token = _register_and_login(client)

    _create_app(client, token, company="Alpha Ltd", role="DevOps Engineer")
    _create_app(client, token, company="Beta LLC", role="Cloud Architect")

    res = client.get("/api/v1/applications", headers=_auth(token))
    assert res.status_code == 200
    apps = res.json()
    assert isinstance(apps, list)
    companies = [a["company"] for a in apps]
    assert "Alpha Ltd" in companies
    assert "Beta LLC" in companies


def test_filter_applications_by_status(client):
    """Applications filtered by status only return matching records."""
    token = _register_and_login(client)

    _create_app(client, token, company="FilterCo A", role="Eng 1", status="Applied")
    _create_app(client, token, company="FilterCo B", role="Eng 2", status="Offer")

    # Filter Applied
    res_applied = client.get("/api/v1/applications?status=Applied", headers=_auth(token))
    assert res_applied.status_code == 200
    for a in res_applied.json():
        assert a["status"] == "Applied"

    # Filter Offer
    res_offer = client.get("/api/v1/applications?status=Offer", headers=_auth(token))
    assert res_offer.status_code == 200
    for a in res_offer.json():
        assert a["status"] == "Offer"


def test_update_application_stage_and_notes(client):
    """Update an application's status stage and notes field."""
    token = _register_and_login(client)
    app = _create_app(client, token, company="UpdateCo", role="Platform Engineer", status="Applied")
    app_id = app["id"]

    update_res = client.put(f"/api/v1/applications/{app_id}", json={
        "status": "Interview",
        "notes": "Technical phone screen scheduled for next Tuesday",
        "salary": "$160,000",
    }, headers=_auth(token))

    assert update_res.status_code == 200, f"Update failed: {update_res.text}"
    updated = update_res.json()
    assert updated["status"] == "Interview"
    assert updated["notes"] == "Technical phone screen scheduled for next Tuesday"
    assert updated["salary"] == "$160,000"
    assert updated["company"] == "UpdateCo"   # unchanged fields preserved


def test_get_single_application(client):
    """GET /applications/{id} returns the correct application."""
    token = _register_and_login(client)
    app = _create_app(client, token, company="SingleCo", role="SRE", match_score=91.0)
    app_id = app["id"]

    res = client.get(f"/api/v1/applications/{app_id}", headers=_auth(token))
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == app_id
    assert data["company"] == "SingleCo"
    assert data["match_score"] == 91.0


def test_application_stats_funnel(client):
    """Stats endpoint calculates correct totals across the pipeline."""
    token = _register_and_login(client)

    statuses = ["Applied", "Applied", "Screening", "Interview", "Offer", "Rejected"]
    for i, s in enumerate(statuses):
        _create_app(client, token, company=f"Stats Co {i}", role=f"Eng {i}", status=s, match_score=float(60 + i * 5))

    res = client.get("/api/v1/applications/stats", headers=_auth(token))
    assert res.status_code == 200, f"Stats failed: {res.text}"
    stats = res.json()

    assert stats["total"] >= len(statuses)
    assert stats["applied"] >= 2
    assert stats["screening"] >= 1
    assert stats["interview"] >= 1
    assert stats["offer"] >= 1
    assert stats["rejected"] >= 1
    assert stats["average_match_score"] > 0


def test_delete_application(client):
    """DELETE removes the application; subsequent GET returns 404."""
    token = _register_and_login(client)
    app = _create_app(client, token, company="DeleteCo", role="Backend Dev")
    app_id = app["id"]

    del_res = client.delete(f"/api/v1/applications/{app_id}", headers=_auth(token))
    assert del_res.status_code == 200
    assert "deleted" in del_res.json()["message"].lower()

    get_res = client.get(f"/api/v1/applications/{app_id}", headers=_auth(token))
    assert get_res.status_code == 404

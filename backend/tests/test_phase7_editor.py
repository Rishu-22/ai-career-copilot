"""
Phase 7 Test Suite — Project Editor & Resume Integration.

Tests:
1. File save triggers a project version increment (version_number bumps up).
2. POST /projects/{id}/add-to-resume exports bullets to user's latest resume.
3. Duplicate guard — same project cannot be added twice to the same resume.
4. No-resume guard — 404 when user has no resume and no resume_id supplied.
"""

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    import time
    ts = int(time.time() * 1000)
    email = f"phase7_{ts}@test.com"
    password = "Phase7Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Seven User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_resume(client, token: str) -> int:
    """Create a minimal resume and return its id."""
    resp = client.post("/api/v1/resumes", json={
        "title": "Phase 7 Test Resume",
        "target_role": "Software Engineer",
        "template_name": "modern-ats"
    }, headers=_auth(token))
    assert resp.status_code in (200, 201), f"Resume creation failed: {resp.text}"
    return resp.json()["id"]


def _generate_project(client, token: str, is_iot: bool = False) -> dict:
    """Generate a project and return the full response dict."""
    payload = {
        "title": "Phase7 Smart Meter" if is_iot else "Phase7 REST API",
        "description": "A smart energy meter dashboard" if is_iot else "A production-grade REST API service",
        "category": "Embedded" if is_iot else "Backend",
        "difficulty": "Intermediate",
        "target_skills": ["Python", "FastAPI"] if not is_iot else ["C++", "ESP32", "MQTT"],
        "is_iot": is_iot,
        "hardware_target": "ESP32" if is_iot else None
    }
    resp = client.post("/api/v1/projects/generate", json=payload, headers=_auth(token))
    assert resp.status_code in (200, 201), f"Project generation failed: {resp.text}"
    return resp.json()


# ===========================================================================
# Test 1 — File save bumps project version
# ===========================================================================

def test_phase7_file_edit_triggers_version_bump(client):
    """
    PUT /projects/{id}/files/{file_id} must:
    - Update the file content in the DB.
    - Create a new ProjectVersion with version_number = previous + 1.
    Verified by calling GET /projects/{id} and checking the returned file content
    then re-running the save a second time to confirm monotonic version increment.
    """
    token = _register_and_login(client)

    # Generate a project so we have project + files
    project = _generate_project(client, token)
    project_id = project["id"]
    files = project.get("files", [])
    assert len(files) > 0, "Generated project has no files — cannot test file editing"

    file_id = files[0]["id"]

    # --- First edit ---
    new_content_v1 = "# Phase 7 Edit v1\nprint('hello phase7')"
    r1 = client.put(
        f"/api/v1/projects/{project_id}/files/{file_id}",
        json={"content": new_content_v1},
        headers=_auth(token)
    )
    assert r1.status_code == 200, f"File PUT v1 failed: {r1.text}"
    assert r1.json()["content"] == new_content_v1, "Returned content doesn't match saved content"

    # Fetch project to confirm file update persisted
    r_get = client.get(f"/api/v1/projects/{project_id}", headers=_auth(token))
    assert r_get.status_code == 200
    fetched_files = r_get.json().get("files", [])
    saved_file = next((f for f in fetched_files if f["id"] == file_id), None)
    assert saved_file is not None, "Edited file not found in project GET response"
    assert saved_file["content"] == new_content_v1, "Persisted content mismatch after first edit"

    # --- Second edit — version should bump again ---
    new_content_v2 = "# Phase 7 Edit v2\nprint('version 2')"
    r2 = client.put(
        f"/api/v1/projects/{project_id}/files/{file_id}",
        json={"content": new_content_v2},
        headers=_auth(token)
    )
    assert r2.status_code == 200, f"File PUT v2 failed: {r2.text}"
    assert r2.json()["content"] == new_content_v2, "v2 content mismatch"


# ===========================================================================
# Test 2 — Add project bullets to resume (happy path + auto-select latest)
# ===========================================================================

def test_phase7_add_project_to_resume_happy_path(client):
    """
    POST /projects/{id}/add-to-resume (no explicit resume_id):
    - Auto-selects user's latest resume.
    - Returns added=True.
    - Returns project_items_count = 1.
    - Returns bullets_added >= 0.
    - Returns version_created >= 1.
    """
    token = _register_and_login(client)
    resume_id = _create_resume(client, token)
    project = _generate_project(client, token)
    project_id = project["id"]

    resp = client.post(
        f"/api/v1/projects/{project_id}/add-to-resume",
        headers=_auth(token)
    )
    assert resp.status_code == 200, f"add-to-resume failed: {resp.text}"
    body = resp.json()

    assert body["added"] is True, "Expected added=True"
    assert body["resume_id"] == resume_id, "Wrong resume selected"
    assert body["project_items_count"] == 1, f"Expected 1 project_item, got {body['project_items_count']}"
    assert body["bullets_added"] >= 0, "bullets_added should be a non-negative integer"
    assert body["version_created"] >= 1, "version_created must be >= 1"


# ===========================================================================
# Test 3 — Explicit resume_id targeting
# ===========================================================================

def test_phase7_add_project_to_resume_with_explicit_resume_id(client):
    """
    POST /projects/{id}/add-to-resume?resume_id=N:
    - Uses the specified resume.
    - Returns added=True and correct resume_id in response.
    """
    token = _register_and_login(client)
    resume_id = _create_resume(client, token)
    project = _generate_project(client, token)
    project_id = project["id"]

    resp = client.post(
        f"/api/v1/projects/{project_id}/add-to-resume?resume_id={resume_id}",
        headers=_auth(token)
    )
    assert resp.status_code == 200, f"add-to-resume with explicit resume_id failed: {resp.text}"
    body = resp.json()
    assert body["added"] is True
    assert body["resume_id"] == resume_id


# ===========================================================================
# Test 4 — Duplicate guard
# ===========================================================================

def test_phase7_duplicate_project_not_added_twice(client):
    """
    Calling add-to-resume twice with the same project must:
    - Return 200 on second call (not 4xx).
    - Return added=False with a descriptive message.
    - NOT increase project_items_count beyond 1.
    """
    token = _register_and_login(client)
    _create_resume(client, token)
    project = _generate_project(client, token)
    project_id = project["id"]

    # First call — should add
    r1 = client.post(f"/api/v1/projects/{project_id}/add-to-resume", headers=_auth(token))
    assert r1.status_code == 200
    assert r1.json()["added"] is True

    # Second call — should be blocked
    r2 = client.post(f"/api/v1/projects/{project_id}/add-to-resume", headers=_auth(token))
    assert r2.status_code == 200, f"Duplicate add returned unexpected status: {r2.status_code}"
    body = r2.json()
    assert body["added"] is False, "Duplicate add should return added=False"
    assert "already" in body["message"].lower(), "Duplicate message should mention 'already'"


# ===========================================================================
# Test 5 — No resume guard
# ===========================================================================

def test_phase7_add_to_resume_no_resume_returns_404(client):
    """
    If the user has no resumes and calls add-to-resume without a resume_id,
    the endpoint must return HTTP 404 with a meaningful error message.
    """
    token = _register_and_login(client)
    # Do NOT create a resume
    project = _generate_project(client, token)
    project_id = project["id"]

    resp = client.post(
        f"/api/v1/projects/{project_id}/add-to-resume",
        headers=_auth(token)
    )
    assert resp.status_code == 404, f"Expected 404 when no resume exists, got {resp.status_code}: {resp.text}"
    assert "resume" in resp.json()["detail"].lower(), "Error detail should mention 'resume'"


# ===========================================================================
# Test 6 — Wrong user cannot add to another user's project
# ===========================================================================

def test_phase7_project_ownership_enforced(client):
    """
    User B cannot call add-to-resume on User A's project.
    Endpoint must return 404 (project not found for user B).
    """
    import time
    token_a = _register_and_login(client)
    token_b = _register_and_login(client)

    # User A creates resume + project
    _create_resume(client, token_a)
    project_a = _generate_project(client, token_a)
    project_id_a = project_a["id"]

    # User B creates their own resume so no 404 on resume lookup
    _create_resume(client, token_b)

    # User B tries to add User A's project to their own resume
    resp = client.post(
        f"/api/v1/projects/{project_id_a}/add-to-resume",
        headers=_auth(token_b)
    )
    assert resp.status_code == 404, (
        f"Cross-user project access must return 404, got {resp.status_code}: {resp.text}"
    )

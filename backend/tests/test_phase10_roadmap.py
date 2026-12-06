"""
Phase 10 Test Suite — Career Roadmap Generation & Milestone Progression.

Tests:
1. POST /roadmap/generate creates a structured multi-milestone roadmap.
2. GET /roadmap/current retrieves active roadmap with milestones and action items.
3. GET /roadmap lists all user roadmaps.
4. GET /roadmap/{id} retrieves roadmap details.
5. PUT /roadmap/{id}/milestones/{mid} updates milestone completion & recalculates overall progress.
6. PUT /roadmap/{id}/milestones/{mid} updates action items and auto-completes milestone when all items are done.
7. DELETE /roadmap/{id} removes roadmap.
"""

import pytest
import time

def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    ts = int(time.time() * 1000)
    email = f"phase10_{ts}@test.com"
    password = "Phase10Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Ten User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_roadmap_current_empty_initially(client):
    """GET /roadmap/current returns None when no roadmap has been generated."""
    token = _register_and_login(client)
    res = client.get("/api/v1/roadmap/current", headers=_auth(token))
    assert res.status_code == 200
    assert res.json() is None


def test_roadmap_generation_and_retrieval(client):
    """POST /roadmap/generate produces structured milestones; GET /roadmap/current retrieves it."""
    token = _register_and_login(client)

    payload = {
        "target_role": "Staff Distributed Systems Engineer",
        "timeframe_weeks": 16,
        "focus_areas": ["Distributed Systems", "Kubernetes", "Kafka"]
    }
    gen_res = client.post("/api/v1/roadmap/generate", json=payload, headers=_auth(token))
    assert gen_res.status_code == 201
    roadmap = gen_res.json()
    assert roadmap["target_role"] == "Staff Distributed Systems Engineer"
    assert roadmap["timeframe_weeks"] == 16
    assert roadmap["progress_percentage"] == 0.0
    assert len(roadmap["milestones"]) >= 3
    assert "id" in roadmap

    # Verify first milestone structure
    m1 = roadmap["milestones"][0]
    assert "phase_label" in m1
    assert len(m1["action_items"]) > 0
    assert len(m1["topics"]) > 0
    assert len(m1["recommended_projects"]) > 0

    # Retrieve via /roadmap/current
    curr_res = client.get("/api/v1/roadmap/current", headers=_auth(token))
    assert curr_res.status_code == 200
    curr_roadmap = curr_res.json()
    assert curr_roadmap["id"] == roadmap["id"]
    assert curr_roadmap["target_role"] == "Staff Distributed Systems Engineer"


def test_roadmap_milestone_progression_lifecycle(client):
    """Update milestone and action items -> verify progress recalculation -> delete."""
    token = _register_and_login(client)

    # 1. Generate roadmap
    gen_res = client.post("/api/v1/roadmap/generate", json={
        "target_role": "Senior Cloud Architect",
        "timeframe_weeks": 12
    }, headers=_auth(token))
    assert gen_res.status_code == 201
    roadmap = gen_res.json()
    roadmap_id = roadmap["id"]
    milestone_id = roadmap["milestones"][0]["id"]
    initial_items = roadmap["milestones"][0]["action_items"]

    # 2. Update milestone action items to complete all
    updated_items = [
        {**it, "is_done": True} for it in initial_items
    ]
    put_res = client.put(
        f"/api/v1/roadmap/{roadmap_id}/milestones/{milestone_id}",
        json={"action_items": updated_items},
        headers=_auth(token)
    )
    assert put_res.status_code == 200
    m_data = put_res.json()
    assert m_data["is_completed"] is True

    # 3. Verify roadmap overall progress bumped
    get_res = client.get(f"/api/v1/roadmap/{roadmap_id}", headers=_auth(token))
    assert get_res.status_code == 200
    updated_roadmap = get_res.json()
    assert updated_roadmap["progress_percentage"] > 0.0

    # 4. List roadmaps
    list_res = client.get("/api/v1/roadmap", headers=_auth(token))
    assert list_res.status_code == 200
    all_roadmaps = list_res.json()
    assert len(all_roadmaps) >= 1

    # 5. Delete roadmap
    del_res = client.delete(f"/api/v1/roadmap/{roadmap_id}", headers=_auth(token))
    assert del_res.status_code == 200

    # 6. Verify 404 after deletion
    del_check = client.get(f"/api/v1/roadmap/{roadmap_id}", headers=_auth(token))
    assert del_check.status_code == 404

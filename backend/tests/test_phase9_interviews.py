"""
Phase 9 Test Suite — Interview Preparation & Mock Interviews.

Tests:
1. POST /interviews creates a session with questions.
2. GET /interviews lists user sessions.
3. GET /interviews/{id} retrieves session details.
4. POST /interviews/{id}/questions/{qid}/answer evaluates user answer.
5. POST /interviews/{id}/complete aggregates score and generates InterviewResult.
6. GET /interviews/bank/questions returns curated questions with filtering.
7. DELETE /interviews/{id} removes interview session.
"""

import pytest
import time


def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    ts = int(time.time() * 1000)
    email = f"phase9_{ts}@test.com"
    password = "Phase9Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Nine User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_question_bank_browse(client):
    """GET /interviews/bank/questions returns question bank items and supports filtering."""
    token = _register_and_login(client)
    res = client.get("/api/v1/interviews/bank/questions", headers=_auth(token))
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 3
    assert any(q["category"] == "System Design" for q in items)

    # Filter by category
    filter_res = client.get("/api/v1/interviews/bank/questions?category=Behavioral", headers=_auth(token))
    assert filter_res.status_code == 200
    filtered = filter_res.json()
    assert all(q["category"] == "Behavioral" for q in filtered)


def test_mock_interview_creation_and_listing(client):
    """POST /interviews generates interview session with questions; GET lists them."""
    token = _register_and_login(client)
    payload = {
        "role_title": "Senior Backend Architect",
        "interview_type": "Technical",
        "difficulty": "Hard",
        "num_questions": 3
    }
    create_res = client.post("/api/v1/interviews", json=payload, headers=_auth(token))
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["role_title"] == "Senior Backend Architect"
    assert data["status"] == "in_progress"
    assert len(data["questions"]) == 3
    assert "id" in data

    # List interviews
    list_res = client.get("/api/v1/interviews", headers=_auth(token))
    assert list_res.status_code == 200
    interviews = list_res.json()
    assert len(interviews) >= 1
    assert any(i["id"] == data["id"] for i in interviews)


def test_mock_interview_full_lifecycle(client):
    """Create session -> Answer question -> Complete interview -> Verify aggregate result -> Delete."""
    token = _register_and_login(client)

    # 1. Create session
    create_res = client.post("/api/v1/interviews", json={
        "role_title": "Full Stack Engineer",
        "interview_type": "System Design",
        "difficulty": "Medium",
        "num_questions": 2
    }, headers=_auth(token))
    assert create_res.status_code == 201
    interview = create_res.json()
    interview_id = interview["id"]
    question_id = interview["questions"][0]["id"]

    # 2. Submit answer
    answer_payload = {
        "user_answer": "I would implement an asynchronous queue with Redis and Celery, adding circuit breakers to prevent cascade failures and maintaining an active read replica cache.",
        "time_spent_seconds": 120
    }
    ans_res = client.post(
        f"/api/v1/interviews/{interview_id}/questions/{question_id}/answer",
        json=answer_payload,
        headers=_auth(token)
    )
    assert ans_res.status_code == 200
    answered_q = ans_res.json()
    assert answered_q["score"] > 0
    assert answered_q["ai_evaluation"] is not None

    # 3. Complete interview
    comp_res = client.post(f"/api/v1/interviews/{interview_id}/complete", headers=_auth(token))
    assert comp_res.status_code == 200
    completed = comp_res.json()
    assert completed["status"] == "completed"
    assert completed["score"] > 0
    assert completed["result"] is not None
    assert completed["result"]["technical_depth_score"] > 0
    assert len(completed["result"]["strengths"]) > 0

    # 4. Delete session
    del_res = client.delete(f"/api/v1/interviews/{interview_id}", headers=_auth(token))
    assert del_res.status_code == 200

    # 5. Verify deleted
    get_res = client.get(f"/api/v1/interviews/{interview_id}", headers=_auth(token))
    assert get_res.status_code == 404

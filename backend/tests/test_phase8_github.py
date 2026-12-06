"""
Phase 8 Test Suite — GitHub OAuth & Project Repository Publishing.

Tests:
1. GET /github/connect returns authorization URL and configuration status.
2. GET /github/status returns null when user is not connected.
3. POST /github/callback exchanges code, fetches profile, and saves GitHubConnection.
4. GET /github/status returns linked profile after callback.
5. POST /github/publish/{project_id} without connection returns 400 error.
6. POST /github/publish/{project_id} with connection creates repo and records repository.
7. GET /github/repositories lists published repositories.
8. DELETE /github/disconnect unlinks connection.
"""

import pytest
import time


def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    ts = int(time.time() * 1000)
    email = f"phase8_{ts}@test.com"
    password = "Phase8Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Eight User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _generate_project(client, token: str) -> dict:
    """Generate a project for testing publishing."""
    payload = {
        "title": "Phase8 Microservice",
        "description": "High-throughput asynchronous microservice",
        "category": "Backend",
        "difficulty": "Advanced",
        "target_skills": ["Python", "FastAPI", "Docker"],
        "is_iot": False
    }
    resp = client.post("/api/v1/projects/generate", json=payload, headers=_auth(token))
    assert resp.status_code in (200, 201), f"Project generation failed: {resp.text}"
    return resp.json()


def test_github_connect_url(client):
    """GET /github/connect returns auth url and configuration flag."""
    token = _register_and_login(client)
    res = client.get("/api/v1/github/connect", headers=_auth(token))
    assert res.status_code == 200
    data = res.json()
    assert "auth_url" in data
    assert "client_id_configured" in data
    assert "github.com/login/oauth/authorize" in data["auth_url"]


def test_github_status_disconnected(client):
    """GET /github/status returns None when no GitHub account is linked."""
    token = _register_and_login(client)
    res = client.get("/api/v1/github/status", headers=_auth(token))
    assert res.status_code == 200
    assert res.json() is None


def test_github_oauth_callback_and_status(client):
    """POST /github/callback connects account and updates status."""
    token = _register_and_login(client)

    # 1. Callback exchange
    callback_res = client.post(
        "/api/v1/github/callback",
        json={"code": "simulated_code_12345"},
        headers=_auth(token)
    )
    assert callback_res.status_code == 200
    conn = callback_res.json()
    assert conn["github_username"] == "octocat-dev"
    assert "id" in conn

    # 2. Status verification
    status_res = client.get("/api/v1/github/status", headers=_auth(token))
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data is not None
    assert status_data["github_username"] == "octocat-dev"


def test_github_publish_without_connection_fails(client):
    """Publishing without connected GitHub returns 400."""
    token = _register_and_login(client)
    project = _generate_project(client, token)

    pub_res = client.post(
        f"/api/v1/github/publish/{project['id']}",
        json={"repo_name": "unauthorized-repo"},
        headers=_auth(token)
    )
    assert pub_res.status_code == 400
    assert "connect" in pub_res.json()["detail"].lower()


def test_github_publish_project_lifecycle(client):
    """Full lifecycle: Connect GitHub -> Publish Project -> List Repositories -> Disconnect."""
    token = _register_and_login(client)
    project = _generate_project(client, token)

    # 1. Connect
    client.post(
        "/api/v1/github/callback",
        json={"code": "simulated_code_publish"},
        headers=_auth(token)
    )

    # 2. Publish Project
    pub_res = client.post(
        f"/api/v1/github/publish/{project['id']}",
        json={
            "repo_name": "ai-copilot-test-repo",
            "is_private": False,
            "commit_message": "Automated initial commit"
        },
        headers=_auth(token)
    )
    assert pub_res.status_code == 200
    pub_data = pub_res.json()
    assert pub_data["success"] is True
    assert pub_data["files_committed"] > 0
    assert pub_data["repository"]["repo_name"] == "ai-copilot-test-repo"
    assert "github.com" in pub_data["repository"]["repo_url"]

    # 3. List Repositories
    repos_res = client.get("/api/v1/github/repositories", headers=_auth(token))
    assert repos_res.status_code == 200
    repos = repos_res.json()
    assert len(repos) >= 1
    assert any(r["repo_name"] == "ai-copilot-test-repo" for r in repos)

    # 4. Disconnect
    disc_res = client.delete("/api/v1/github/disconnect", headers=_auth(token))
    assert disc_res.status_code == 200

    # 5. Verify disconnected
    status_res = client.get("/api/v1/github/status", headers=_auth(token))
    assert status_res.status_code == 200
    assert status_res.json() is None

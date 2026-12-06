"""
Phase 18 Test Suite — User Settings, Security Credentials & GDPR Account Deletion.

Tests:
1. View user settings & preferences (GET /settings).
2. Change password happy path (PUT /settings/password) and subsequent login verification.
3. Change password rejection with wrong old password.
4. Update user preferences & profile headline/role (PUT /settings/preferences).
5. GDPR complete data export (GET /settings/export-data).
6. Account deletion rejection on missing confirmation word or wrong password.
7. Account deletion happy path (DELETE /settings/account) and subsequent 401 login rejection.
"""

import time
import pytest


def _register_and_login(client, prefix="p18") -> tuple[str, int, str, str]:
    """Register a user and return (token, user_id, email, password)."""
    ts = int(time.time() * 1000)
    email = f"{prefix}_{ts}@test.com"
    password = "Phase18Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Eighteen User"
    })
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    token = reg.json()["access_token"]
    return token, user_id, email, password


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_get_user_settings(client):
    """GET /settings returns current account details and preference flags."""
    token, user_id, email, _ = _register_and_login(client, prefix="p18view")

    res = client.get("/api/v1/settings", headers=_auth(token))
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == user_id
    assert data["email"] == email
    assert "email_job_alerts" in data
    assert "theme" in data


def test_change_password_flow(client):
    """PUT /settings/password verifies old password and enables new credentials."""
    token, _, email, old_password = _register_and_login(client, prefix="p18pwd")
    new_password = "NewSecretPassword!2026"

    # 1. Attempt with incorrect old password -> 400
    bad_res = client.put("/api/v1/settings/password", json={
        "current_password": "WrongPassword123!",
        "new_password": new_password
    }, headers=_auth(token))
    assert bad_res.status_code == 400
    assert "incorrect" in bad_res.json()["detail"].lower()

    # 2. Attempt with identical password -> 400
    same_res = client.put("/api/v1/settings/password", json={
        "current_password": old_password,
        "new_password": old_password
    }, headers=_auth(token))
    assert same_res.status_code == 400
    assert "different" in same_res.json()["detail"].lower()

    # 3. Successful password change
    ok_res = client.put("/api/v1/settings/password", json={
        "current_password": old_password,
        "new_password": new_password
    }, headers=_auth(token))
    assert ok_res.status_code == 200

    # 4. Old password fails login
    old_login = client.post("/api/v1/auth/login", json={"email": email, "password": old_password})
    assert old_login.status_code == 401

    # 5. New password succeeds
    new_login = client.post("/api/v1/auth/login", json={"email": email, "password": new_password})
    assert new_login.status_code == 200
    assert "access_token" in new_login.json()


def test_update_preferences(client):
    """PUT /settings/preferences updates user name and notification options."""
    token, _, _, _ = _register_and_login(client, prefix="p18pref")

    res = client.put("/api/v1/settings/preferences", json={
        "full_name": "Updated Professional Name",
        "theme": "light",
        "email_job_alerts": False,
        "profile_visibility": "public"
    }, headers=_auth(token))

    assert res.status_code == 200
    data = res.json()
    assert data["full_name"] == "Updated Professional Name"
    assert data["theme"] == "light"
    assert data["email_job_alerts"] is False
    assert data["profile_visibility"] == "public"


def test_gdpr_data_export(client):
    """GET /settings/export-data returns machine-readable JSON archive of all entities."""
    token, user_id, email, _ = _register_and_login(client, prefix="p18gdpr")

    # Add an in-app notification to test cross-table export
    client.post("/api/v1/notifications", json={
        "title": "Welcome notification",
        "message": "Testing GDPR package export"
    }, headers=_auth(token))

    res = client.get("/api/v1/settings/export-data", headers=_auth(token))
    assert res.status_code == 200
    archive = res.json()

    # Validate top-level metadata & GDPR Article 20 notice
    assert "export_id" in archive
    assert "gdpr_notice" in archive
    assert archive["user"]["email"] == email

    # Validate relational buckets
    assert "profile" in archive
    assert "resumes" in archive
    assert "jobs" in archive
    assert "projects" in archive
    assert "applications" in archive
    assert "interviews" in archive
    assert "roadmaps" in archive
    assert "notifications" in archive
    assert len(archive["notifications"]) >= 1


def test_gdpr_account_deletion_flow(client):
    """DELETE /settings/account requires confirmation word and password, then purges all user data."""
    token, _, email, password = _register_and_login(client, prefix="p18erasure")

    # 1. Missing confirmation word 'DELETE' -> 400
    bad_conf = client.request("DELETE", "/api/v1/settings/account", json={
        "password": password,
        "confirmation": "CANCEL"
    }, headers=_auth(token))
    assert bad_conf.status_code == 400
    assert "DELETE" in bad_conf.json()["detail"]

    # 2. Wrong password -> 400
    bad_pwd = client.request("DELETE", "/api/v1/settings/account", json={
        "password": "WrongPassword123!",
        "confirmation": "DELETE"
    }, headers=_auth(token))
    assert bad_pwd.status_code == 400
    assert "password" in bad_pwd.json()["detail"].lower()

    # 3. Successful account erasure
    del_res = client.request("DELETE", "/api/v1/settings/account", json={
        "password": password,
        "confirmation": "DELETE"
    }, headers=_auth(token))
    assert del_res.status_code == 200
    assert "permanently deleted" in del_res.json()["message"]

    # 4. Attempt login with deleted credentials -> 401 Unauthorized
    login_res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login_res.status_code == 401

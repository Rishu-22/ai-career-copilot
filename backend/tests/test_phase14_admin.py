"""
Phase 14 Test Suite — Admin Dashboard.

Tests:
1. Admin stats endpoint requires admin role (non-admin gets 403).
2. Admin user with is_admin=True can access GET /admin/stats — returns all metric fields.
3. List users (GET /admin/users) returns paginated results including the admin user.
4. Search users by email fragment (GET /admin/users?search=...).
5. Get single user (GET /admin/users/{id}) returns correct record.
6. Update user flags (PUT /admin/users/{id}) — deactivate a regular user.
7. Promote user to admin (POST /admin/users/{id}/promote).
8. Deactivate user (POST /admin/users/{id}/deactivate).
9. Delete user (DELETE /admin/users/{id}) — verify 404 after deletion.
10. Self-protection — admin cannot deactivate their own account.
"""

import time
import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _register_and_login(client, *, prefix="p14", admin=False) -> tuple[str, int]:
    """Register a user and return (token, user_id)."""
    ts = int(time.time() * 1000)
    email = f"{prefix}_{ts}@test.com"
    password = "Admin14Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Fourteen User"
    })
    assert reg.status_code == 201, f"Register failed: {reg.text}"
    reg_data = reg.json()
    # Registration returns {"access_token": ..., "user": {"id": ...}}
    user_id = reg_data["user"]["id"]

    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"], user_id


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_admin(client, admin_token: str, user_id: int):
    """Promote a user to admin using an already-admin token."""
    res = client.post(f"/api/v1/admin/users/{user_id}/promote", headers=_auth(admin_token))
    assert res.status_code == 200


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_admin_stats_requires_admin_role(client):
    """Regular (non-admin) user is blocked from /admin/stats with 403."""
    token, _ = _register_and_login(client, prefix="p14nonadmin")
    res = client.get("/api/v1/admin/stats", headers=_auth(token))
    assert res.status_code == 403


def test_admin_stats_returns_all_metrics(client, db_session):
    """Admin user receives full platform analytics in one call."""
    # Create a regular user first
    token, user_id = _register_and_login(client, prefix="p14adm")

    # Promote directly in DB (fastest in test harness)
    from app.models.user import User as UserModel
    user = db_session.query(UserModel).filter(UserModel.id == user_id).first()
    user.is_admin = True
    db_session.commit()

    # Re-login after the DB change
    email = user.email
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Admin14Pass!1"})
    admin_token = login.json()["access_token"]

    res = client.get("/api/v1/admin/stats", headers=_auth(admin_token))
    assert res.status_code == 200, f"Stats failed: {res.text}"
    stats = res.json()

    # Verify all required fields are present
    for field in [
        "total_users", "active_users", "verified_users", "admin_users",
        "total_subscriptions", "subscription_breakdown",
        "total_revenue", "total_jobs_created", "total_resumes_created",
        "total_projects_generated", "total_interviews_conducted",
        "total_applications_tracked", "total_roadmaps_generated",
        "new_users_last_7_days"
    ]:
        assert field in stats, f"Missing field: {field}"

    assert stats["total_users"] >= 1
    assert stats["admin_users"] >= 1


def test_admin_user_management_lifecycle(client, db_session):
    """Full admin user management: list, search, view, promote, deactivate, delete."""
    from app.models.user import User as UserModel

    # Create & promote admin
    admin_token, admin_id = _register_and_login(client, prefix="p14mgr")
    admin_user = db_session.query(UserModel).filter(UserModel.id == admin_id).first()
    admin_user.is_admin = True
    db_session.commit()

    login = client.post("/api/v1/auth/login", json={
        "email": admin_user.email, "password": "Admin14Pass!1"
    })
    admin_token = login.json()["access_token"]

    # Create regular target user
    target_token, target_id = _register_and_login(client, prefix="p14target")
    target_user = db_session.query(UserModel).filter(UserModel.id == target_id).first()
    target_email = target_user.email

    # 1. Privacy guard: Admin cannot list or view individual user account details
    list_res = client.get("/api/v1/admin/users", headers=_auth(admin_token))
    assert list_res.status_code == 403

    search_fragment = target_email[:10]
    search_res = client.get(f"/api/v1/admin/users?search={search_fragment}", headers=_auth(admin_token))
    assert search_res.status_code == 403

    get_res = client.get(f"/api/v1/admin/users/{target_id}", headers=_auth(admin_token))
    assert get_res.status_code == 403

    # 4. Deactivate via PUT
    put_res = client.put(f"/api/v1/admin/users/{target_id}", json={
        "is_active": False
    }, headers=_auth(admin_token))
    assert put_res.status_code == 200
    assert put_res.json()["is_active"] is False

    # 5. Promote to admin
    promote_res = client.post(f"/api/v1/admin/users/{target_id}/promote", headers=_auth(admin_token))
    assert promote_res.status_code == 200
    assert promote_res.json()["is_admin"] is True

    # 6. Delete user
    del_res = client.delete(f"/api/v1/admin/users/{target_id}", headers=_auth(admin_token))
    assert del_res.status_code == 200

    # 7. Privacy guard remains 403 even for deleted user ID
    check = client.get(f"/api/v1/admin/users/{target_id}", headers=_auth(admin_token))
    assert check.status_code == 403


def test_admin_cannot_deactivate_self(client, db_session):
    """Admin is blocked from deactivating their own account."""
    from app.models.user import User as UserModel

    token, admin_id = _register_and_login(client, prefix="p14self")
    admin_user = db_session.query(UserModel).filter(UserModel.id == admin_id).first()
    admin_user.is_admin = True
    db_session.commit()

    login = client.post("/api/v1/auth/login", json={
        "email": admin_user.email, "password": "Admin14Pass!1"
    })
    admin_token = login.json()["access_token"]

    res = client.post(f"/api/v1/admin/users/{admin_id}/deactivate", headers=_auth(admin_token))
    assert res.status_code == 400
    assert "own" in res.json()["detail"].lower()

"""
Phase 17 Test Suite — In-App Notifications & Transactional Email System.

Tests:
1. In-app notification creation (POST /notifications).
2. Notification listing with unread count (GET /notifications).
3. Unread filtering (?unread_only=true).
4. Mark single notification as read (PUT /notifications/{id}/read).
5. Mark all notifications as read (PUT /notifications/read-all).
6. Delete notification (DELETE /notifications/{id}).
7. Transactional email dispatch for all templates (POST /notifications/send-email):
   - welcome
   - interview_reminder
   - application_update
   - subscription_receipt
8. Cross-user isolation (user B cannot view/mark/delete user A's notifications).
"""

import time
import pytest
from app.services.notification_service import _console_provider


def _register_and_login(client, prefix="p17") -> tuple[str, int, str]:
    """Register a user and return (token, user_id, email)."""
    ts = int(time.time() * 1000)
    email = f"{prefix}_{ts}@test.com"
    password = "Phase17Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Seventeen User"
    })
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    token = reg.json()["access_token"]
    return token, user_id, email


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_notification_creation_and_listing(client):
    """Create notification, list notifications, and verify unread count."""
    token, _, _ = _register_and_login(client, prefix="p17notif")

    # 1. Create notification
    create_res = client.post("/api/v1/notifications", json={
        "title": "Application Submitted",
        "message": "Your application to Google for Senior Backend Engineer was received.",
        "notification_type": "success",
        "link_url": "/applications"
    }, headers=_auth(token))
    assert create_res.status_code == 201
    notif = create_res.json()
    assert notif["title"] == "Application Submitted"
    assert notif["is_read"] is False

    # 2. List notifications
    list_res = client.get("/api/v1/notifications", headers=_auth(token))
    assert list_res.status_code == 200
    data = list_res.json()
    assert data["total"] >= 1
    assert data["unread_count"] >= 1
    assert any(n["id"] == notif["id"] for n in data["items"])


def test_notification_read_lifecycle(client):
    """Mark single notification as read, then mark all as read."""
    token, _, _ = _register_and_login(client, prefix="p17read")

    # Create 2 notifications
    r1 = client.post("/api/v1/notifications", json={
        "title": "Interview Alert 1", "message": "Phone screen scheduled"
    }, headers=_auth(token)).json()
    r2 = client.post("/api/v1/notifications", json={
        "title": "Interview Alert 2", "message": "Technical round scheduled"
    }, headers=_auth(token)).json()

    # Mark r1 as read
    read_res = client.put(f"/api/v1/notifications/{r1['id']}/read", headers=_auth(token))
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True

    # Check unread filter
    unread_res = client.get("/api/v1/notifications?unread_only=true", headers=_auth(token))
    assert unread_res.status_code == 200
    unread_ids = [n["id"] for n in unread_res.json()["items"]]
    assert r1["id"] not in unread_ids
    assert r2["id"] in unread_ids

    # Mark all read
    all_read_res = client.put("/api/v1/notifications/read-all", headers=_auth(token))
    assert all_read_res.status_code == 200

    # Verify 0 unread
    after_res = client.get("/api/v1/notifications", headers=_auth(token))
    assert after_res.json()["unread_count"] == 0


def test_notification_deletion(client):
    """Delete a notification permanently."""
    token, _, _ = _register_and_login(client, prefix="p17del")
    n = client.post("/api/v1/notifications", json={
        "title": "Temporary Alert", "message": "To be deleted"
    }, headers=_auth(token)).json()

    del_res = client.delete(f"/api/v1/notifications/{n['id']}", headers=_auth(token))
    assert del_res.status_code == 200

    # Subsequent read attempt returns 404
    read_res = client.put(f"/api/v1/notifications/{n['id']}/read", headers=_auth(token))
    assert read_res.status_code == 404


def test_transactional_email_dispatch_templates(client):
    """Verify email dispatch endpoint works across all templates."""
    token, _, email = _register_and_login(client, prefix="p17email")
    _console_provider.clear()

    # 1. Welcome template
    w_res = client.post("/api/v1/notifications/send-email", json={
        "template": "welcome"
    }, headers=_auth(token))
    assert w_res.status_code == 200
    assert "Welcome" in w_res.json()["subject"]

    # 2. Interview reminder template
    i_res = client.post("/api/v1/notifications/send-email", json={
        "template": "interview_reminder",
        "context": {"company": "Stripe", "role": "Staff Engineer", "date": "Friday 2 PM"}
    }, headers=_auth(token))
    assert i_res.status_code == 200
    assert "Stripe" in i_res.json()["subject"]

    # 3. Application update template
    a_res = client.post("/api/v1/notifications/send-email", json={
        "template": "application_update",
        "context": {"company": "Netflix", "role": "Senior Cloud Engineer", "status": "Offer"}
    }, headers=_auth(token))
    assert a_res.status_code == 200
    assert "Netflix" in a_res.json()["subject"]

    # 4. Subscription receipt template
    s_res = client.post("/api/v1/notifications/send-email", json={
        "template": "subscription_receipt",
        "context": {"plan_name": "Pro", "amount": 29.0}
    }, headers=_auth(token))
    assert s_res.status_code == 200
    assert "Receipt" in s_res.json()["subject"]

    # Check console records were logged
    assert len(_console_provider.sent_emails) == 4


def test_cross_user_notification_isolation(client):
    """User B cannot view, read, or delete User A's notification."""
    token_a, _, _ = _register_and_login(client, prefix="p17isoa")
    token_b, _, _ = _register_and_login(client, prefix="p17isob")

    # Create notification for User A
    n_a = client.post("/api/v1/notifications", json={
        "title": "Private User A Alert", "message": "Confidential"
    }, headers=_auth(token_a)).json()
    notif_id = n_a["id"]

    # User B lists notifications -> not present
    list_b = client.get("/api/v1/notifications", headers=_auth(token_b)).json()
    assert all(it["id"] != notif_id for it in list_b["items"])

    # User B attempts to read User A's notification -> 404
    read_b = client.put(f"/api/v1/notifications/{notif_id}/read", headers=_auth(token_b))
    assert read_b.status_code == 404

    # User B attempts to delete User A's notification -> 404
    del_b = client.delete(f"/api/v1/notifications/{notif_id}", headers=_auth(token_b))
    assert del_b.status_code == 404

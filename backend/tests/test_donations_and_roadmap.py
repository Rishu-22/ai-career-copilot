"""
Tests for Donation QR/Link configuration, Admin privacy guard, and Detailed Day-by-Day Roadmap.
"""

import io
import time
from app.models.user import User


def _register(client, db_session=None, make_admin: bool = False, prefix: str = "don"):
    ts = int(time.time() * 1000000)
    email = f"{prefix}_{ts}@test.com"
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Test User"},
    )
    assert reg.status_code == 201
    uid = reg.json()["user"]["id"]
    token = reg.json()["access_token"]
    if make_admin and db_session is not None:
        u = db_session.query(User).filter(User.id == uid).first()
        u.is_admin = True
        db_session.commit()
    return token, uid


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_donation_config_and_admin_upload(client, db_session):
    user_token, _ = _register(client, prefix="donuser")
    admin_token, _ = _register(client, db_session=db_session, make_admin=True, prefix="donadm")

    # Public/authenticated read
    get_res = client.get("/api/v1/donations/config", headers=_auth(user_token))
    assert get_res.status_code == 200
    assert "donation_url" in get_res.json()

    # Non-admin blocked from updating
    forb = client.put(
        "/api/v1/donations/config",
        json={"donation_url": "https://evil.example"},
        headers=_auth(user_token),
    )
    assert forb.status_code == 403

    # Admin updates donation URL and QR URL
    upd = client.put(
        "/api/v1/donations/config",
        json={
            "title": "Support Our Project",
            "donation_url": "https://buymeacoffee.com/copilot",
            "qr_image_url": "https://example.com/qr.png",
        },
        headers=_auth(admin_token),
    )
    assert upd.status_code == 200
    assert upd.json()["donation_url"] == "https://buymeacoffee.com/copilot"

    # Admin uploads QR image file
    upload = client.post(
        "/api/v1/donations/upload-qr",
        files={"file": ("qr.png", io.BytesIO(b"\x89PNG\r\n\x1a\nfakeqr"), "image/png")},
        headers=_auth(admin_token),
    )
    assert upload.status_code == 200
    assert "/api/v1/donations/qr-image" in upload.json()["qr_image_url"]


def test_detailed_roadmap_day_schedule_and_edit(client):
    token, _ = _register(client, prefix="rmap")

    gen = client.post(
        "/api/v1/roadmap/generate",
        json={"target_role": "Backend Engineer", "timeframe_weeks": 8},
        headers=_auth(token),
    )
    assert gen.status_code == 201
    rm = gen.json()
    assert len(rm["milestones"]) >= 4

    first_m = rm["milestones"][0]
    first_day = first_m["action_items"][0]
    assert first_day["day"] == 1
    assert "topic_summary" in first_day and len(first_day["topic_summary"]) > 10
    assert "tasks" in first_day

    # User alters schedule
    altered = list(first_m["action_items"])
    altered[0]["title"] = "Day 1: Altered Schedule Title"
    altered[0]["is_done"] = True

    upd = client.put(
        f"/api/v1/roadmap/{rm['id']}/milestones/{first_m['id']}",
        json={"action_items": altered},
        headers=_auth(token),
    )
    assert upd.status_code == 200
    assert upd.json()["action_items"][0]["title"] == "Day 1: Altered Schedule Title"
    assert upd.json()["action_items"][0]["is_done"] is True

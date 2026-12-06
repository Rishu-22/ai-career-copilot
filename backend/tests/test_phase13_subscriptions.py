"""
Phase 13 Test Suite — Subscriptions, Billing & Usage Limits.

Tests:
1. List available plans (GET /subscriptions/plans) -> Free, Pro, Premium tiers returned.
2. Get current user subscription (GET /subscriptions/current) -> defaults to Free active plan.
3. Check current month usage (GET /subscriptions/usage) -> returns usage counts and plan limits.
4. Create checkout session (POST /subscriptions/checkout-session) -> returns payment URL & session ID.
5. Upgrade plan (POST /subscriptions/upgrade) -> switches to Pro, generates payment, verifies updated plan.
6. Cancel subscription (POST /subscriptions/cancel) -> sets cancel_at_period_end to True.
"""

import time
import pytest


def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    ts = int(time.time() * 1000)
    email = f"phase13_{ts}@test.com"
    password = "Phase13Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Thirteen User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_list_subscription_plans(client):
    """GET /subscriptions/plans returns active tiered plans."""
    token = _register_and_login(client)

    res = client.get("/api/v1/subscriptions/plans", headers=_auth(token))
    assert res.status_code == 200
    plans = res.json()
    assert len(plans) >= 3
    slugs = [p["slug"] for p in plans]
    assert "free" in slugs
    assert "pro" in slugs
    assert "premium" in slugs


def test_get_current_subscription_and_usage(client):
    """New user starts on Free plan with initial month usage tracking."""
    token = _register_and_login(client)

    # 1. Current subscription
    sub_res = client.get("/api/v1/subscriptions/current", headers=_auth(token))
    assert sub_res.status_code == 200
    sub = sub_res.json()
    assert sub["status"] == "active"
    assert sub["cancel_at_period_end"] is False

    # 2. Usage metrics
    usage_res = client.get("/api/v1/subscriptions/usage", headers=_auth(token))
    assert usage_res.status_code == 200
    usage = usage_res.json()
    assert "Free" in usage["plan_name"]
    assert any(k in usage["limits"] for k in ["jobs_per_month", "job_analyses_per_month"])


def test_checkout_session_generation(client):
    """POST /subscriptions/checkout-session returns mock checkout URL."""
    token = _register_and_login(client)

    res = client.post("/api/v1/subscriptions/checkout-session", json={
        "plan_slug": "pro"
    }, headers=_auth(token))
    assert res.status_code == 200
    data = res.json()
    assert "checkout_url" in data
    assert "cs_test_" in data["session_id"]


def test_upgrade_plan_and_cancel_lifecycle(client):
    """User upgrades to Pro plan then requests cancellation at period end."""
    token = _register_and_login(client)

    # 1. Upgrade
    up_res = client.post("/api/v1/subscriptions/upgrade", json={
        "plan_slug": "pro"
    }, headers=_auth(token))
    assert up_res.status_code == 200
    sub = up_res.json()
    assert sub["status"] == "active"

    # 2. Verify usage reflects new plan
    usage_res = client.get("/api/v1/subscriptions/usage", headers=_auth(token))
    assert usage_res.status_code == 200
    usage = usage_res.json()
    assert usage["plan_name"] == "Pro"
    assert usage["limits"]["projects_per_month"] == 15

    # 3. Cancel
    cancel_res = client.post("/api/v1/subscriptions/cancel", headers=_auth(token))
    assert cancel_res.status_code == 200
    assert cancel_res.json()["cancel_at_period_end"] is True

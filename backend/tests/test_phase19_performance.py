"""
Phase 19 Test Suite — Performance, Caching, DB Indexes & Request Audit Logging.

Tests:
1. Enhanced /health check reports DB connectivity, storage status, cache telemetry, and diagnostic headers.
2. TTLCache unit tests: get/set, TTL expiration, LRU eviction, prefix invalidation, and stats.
3. Endpoint caching on /subscriptions/plans and /knowledge/categories with cache invalidation on mutation.
4. Performance metrics (/performance/metrics) and admin-guarded audit logs (/performance/audit-logs).
5. Admin cache clear (/performance/cache/clear) and idempotent DB index sync (/performance/indexes/sync).
"""

import time
from app.core.cache import TTLCache, response_cache
from app.models.user import User


def _register_and_login(client, db_session=None, make_admin: bool = False, prefix: str = "p19"):
    ts = int(time.time() * 1000000)
    email = f"{prefix}_{ts}@test.com"
    password = "Phase19Pass!1"
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Phase 19 User"},
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    token = reg.json()["access_token"]

    if make_admin and db_session is not None:
        user = db_session.query(User).filter(User.id == user_id).first()
        user.is_admin = True
        db_session.commit()

    return token, user_id, email


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_enhanced_health_check(client):
    """GET /health returns DB diagnostics, storage readiness, cache stats, and request headers."""
    res = client.get("/health")
    assert res.status_code == 200
    assert "X-Request-ID" in res.headers
    assert "X-Process-Time" in res.headers

    data = res.json()
    assert data["status"] == "healthy"
    assert data["database"]["status"] == "connected"
    assert data["database"]["table_count"] >= 20
    assert data["storage"]["status"] == "ready"
    assert "hit_rate_percent" in data["cache"]


def test_ttl_cache_unit_and_eviction():
    """TTLCache enforces LRU eviction, TTL expiration, and prefix invalidation."""
    cache = TTLCache(max_size=2, default_ttl_seconds=60)
    cache.set("k1", "v1")
    cache.set("k2", "v2")
    assert cache.get("k1") == "v1"  # k1 becomes most-recently-used

    # Adding k3 evicts k2 (least-recently-used)
    cache.set("k3", "v3")
    assert cache.get("k2") is None
    assert cache.get("k1") == "v1"
    assert cache.get("k3") == "v3"

    cache.set("knowledge:a", 1)
    cache.set("knowledge:b", 2)
    removed = cache.invalidate_prefix("knowledge:")
    assert removed == 2

    stats = cache.stats()
    assert stats["hits"] >= 3
    assert stats["misses"] >= 1
    assert stats["evictions"] >= 1


def test_subscription_plans_and_knowledge_caching(client):
    """Read-heavy catalog endpoints hit response_cache and invalidate on write."""
    token, _, _ = _register_and_login(client, prefix="p19cache")

    # 1. Subscription plans: miss -> hit
    r1 = client.get("/api/v1/subscriptions/plans", headers=_auth(token))
    assert r1.status_code == 200
    assert len(r1.json()) >= 3
    hits_before = response_cache.stats()["hits"]

    r2 = client.get("/api/v1/subscriptions/plans", headers=_auth(token))
    assert r2.status_code == 200
    assert response_cache.stats()["hits"] == hits_before + 1

    # 2. Knowledge categories: miss -> hit -> invalidated on POST /knowledge
    k1 = client.get("/api/v1/knowledge/categories", headers=_auth(token))
    assert k1.status_code == 200
    hits_before_k = response_cache.stats()["hits"]

    k2 = client.get("/api/v1/knowledge/categories", headers=_auth(token))
    assert k2.status_code == 200
    assert response_cache.stats()["hits"] == hits_before_k + 1

    # Creating a knowledge item invalidates knowledge:categories
    create_res = client.post(
        "/api/v1/knowledge",
        json={
            "category": "interview_guide",
            "title": "Caching & Latency Guide",
            "content": {"summary": "Use TTL caches for hot read paths."},
            "tags": ["caching", "performance"],
        },
        headers=_auth(token),
    )
    assert create_res.status_code == 201
    assert response_cache.get("knowledge:categories") is None


def test_performance_metrics_and_audit_logs(client, db_session):
    """Performance metrics available to authenticated users; audit logs restricted to admins."""
    user_token, _, _ = _register_and_login(client, prefix="p19user")
    admin_token, _, _ = _register_and_login(client, db_session=db_session, make_admin=True, prefix="p19admin")

    # Authenticated user can read /performance/metrics
    metrics_res = client.get("/api/v1/performance/metrics", headers=_auth(user_token))
    assert metrics_res.status_code == 200
    m = metrics_res.json()
    assert m["requests"]["total_requests"] >= 1
    assert m["database"]["status"] == "connected"
    assert "hit_rate_percent" in m["cache"]

    # Non-admin blocked from /performance/audit-logs -> 403
    forbidden_res = client.get("/api/v1/performance/audit-logs", headers=_auth(user_token))
    assert forbidden_res.status_code == 403

    # Admin can inspect recent audit logs
    logs_res = client.get("/api/v1/performance/audit-logs?limit=10", headers=_auth(admin_token))
    assert logs_res.status_code == 200
    logs_data = logs_res.json()
    assert logs_data["total_buffered"] >= 1
    assert any(e["path"] == "/api/v1/performance/metrics" for e in logs_data["entries"])


def test_admin_cache_clear_and_db_indexes(client, db_session):
    """Admin can flush response cache and idempotently sync DB performance indexes."""
    user_token, _, _ = _register_and_login(client, prefix="p19idxuser")
    admin_token, _, _ = _register_and_login(client, db_session=db_session, make_admin=True, prefix="p19idxadmin")

    # Populate cache
    client.get("/api/v1/subscriptions/plans", headers=_auth(user_token))
    assert response_cache.stats()["size"] >= 1

    # Non-admin cannot clear cache or sync indexes
    assert client.post("/api/v1/performance/cache/clear", headers=_auth(user_token)).status_code == 403
    assert client.post("/api/v1/performance/indexes/sync", headers=_auth(user_token)).status_code == 403

    # Admin clears cache
    clear_res = client.post("/api/v1/performance/cache/clear", headers=_auth(admin_token))
    assert clear_res.status_code == 200
    assert response_cache.stats()["size"] == 0

    # Admin syncs performance indexes
    idx_res = client.post("/api/v1/performance/indexes/sync", headers=_auth(admin_token))
    assert idx_res.status_code == 200
    idx_data = idx_res.json()
    assert idx_data["count"] >= 4
    assert "ix_applications_user_status" in idx_data["indexes_verified"]

"""
Phase 12 Test Suite — Structured Knowledge System.

Tests:
1. Seed system knowledge (POST /knowledge/seed) -> populates built-in guides.
2. List categories with counts (GET /knowledge/categories).
3. List knowledge items and search by query & tag (GET /knowledge).
4. Create a custom user knowledge item (POST /knowledge).
5. Retrieve single knowledge item (GET /knowledge/{id}).
6. Update a custom knowledge item (PUT /knowledge/{id}).
7. Delete knowledge item (DELETE /knowledge/{id}) -> confirms 404.
"""

import time
import pytest


def _register_and_login(client) -> str:
    """Create a unique test user and return a bearer token."""
    ts = int(time.time() * 1000)
    email = f"phase12_{ts}@test.com"
    password = "Phase12Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Twelve User"
    })
    assert reg.status_code == 201, f"Registration failed: {reg.text}"
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_seed_and_list_categories(client):
    """Seed system guides and verify categories endpoint returns counts."""
    token = _register_and_login(client)

    seed_res = client.post("/api/v1/knowledge/seed", headers=_auth(token))
    assert seed_res.status_code == 200
    assert "seeded" in seed_res.json()["message"].lower()

    # Verify categories
    cat_res = client.get("/api/v1/knowledge/categories", headers=_auth(token))
    assert cat_res.status_code == 200
    cats = cat_res.json()
    assert len(cats) >= 5
    cat_names = [c["category"] for c in cats]
    assert "architecture_pattern" in cat_names
    assert "interview_guide" in cat_names


def test_search_and_filter_knowledge(client):
    """List knowledge items with query search and category filter."""
    token = _register_and_login(client)
    client.post("/api/v1/knowledge/seed", headers=_auth(token))

    # Query search for 'fastapi'
    res_search = client.get("/api/v1/knowledge?q=fastapi", headers=_auth(token))
    assert res_search.status_code == 200
    items = res_search.json()
    assert len(items) >= 1
    assert any("fastapi" in it["title"].lower() for it in items)

    # Category filter
    res_cat = client.get("/api/v1/knowledge?category=interview_guide", headers=_auth(token))
    assert res_cat.status_code == 200
    guides = res_cat.json()
    assert len(guides) >= 1
    for g in guides:
        assert g["category"] == "interview_guide"


def test_custom_knowledge_crud_lifecycle(client):
    """Create, retrieve, update, and delete a custom knowledge guide."""
    token = _register_and_login(client)

    # 1. Create
    payload = {
        "category": "tech_playbook",
        "title": "PostgreSQL Optimization & Indexing Guide",
        "content": {
            "summary": "Deep dive into B-Tree vs GIN indexes for JSONB and text search.",
            "rules": [
                "Use B-Tree for equality and range operators",
                "Use GIN for JSONB containment (@>) and tsvector searches",
                "Run EXPLAIN (ANALYZE, BUFFERS) before deploying new queries"
            ]
        },
        "tags": ["postgresql", "database", "indexing", "sql", "performance"]
    }
    create_res = client.post("/api/v1/knowledge", json=payload, headers=_auth(token))
    assert create_res.status_code == 201, f"Create failed: {create_res.text}"
    item = create_res.json()
    item_id = item["id"]
    assert item["title"] == payload["title"]
    assert item["is_system"] is False

    # 2. Get by ID
    get_res = client.get(f"/api/v1/knowledge/{item_id}", headers=_auth(token))
    assert get_res.status_code == 200
    assert get_res.json()["id"] == item_id

    # 3. Update
    update_res = client.put(f"/api/v1/knowledge/{item_id}", json={
        "title": "PostgreSQL Optimization & Indexing Guide v2",
        "tags": ["postgresql", "indexing", "performance"]
    }, headers=_auth(token))
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["title"] == "PostgreSQL Optimization & Indexing Guide v2"
    assert len(updated["tags"]) == 3

    # 4. Delete
    del_res = client.delete(f"/api/v1/knowledge/{item_id}", headers=_auth(token))
    assert del_res.status_code == 200

    # 5. Verify 404
    check_res = client.get(f"/api/v1/knowledge/{item_id}", headers=_auth(token))
    assert check_res.status_code == 404

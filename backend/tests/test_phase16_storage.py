"""
Phase 16 Test Suite — Cloud Storage, File Uploads & Project ZIP Export.

Tests:
1. Storage status & capabilities (GET /storage/status).
2. Authenticated file upload with valid extension (POST /storage/upload).
3. Rejection of disallowed extensions (e.g. .exe) with 400.
4. File download & byte verification (GET /storage/download/...).
5. Path traversal rejection.
6. Project ZIP archive generation & download (GET /storage/projects/{id}/zip).
7. File deletion & 404 verification (DELETE /storage/files/...).
8. Cross-user file deletion authorization guard (403 for unauthorized users).
"""

import io
import time
import zipfile
import pytest
from app.models.project import Project, ProjectFile


def _register_and_login(client, prefix="p16") -> tuple[str, int]:
    """Register a user and return (token, user_id)."""
    ts = int(time.time() * 1000)
    email = f"{prefix}_{ts}@test.com"
    password = "Phase16Pass!1"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Phase Sixteen User"
    })
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    token = reg.json()["access_token"]
    return token, user_id


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_storage_status(client):
    """GET /storage/status returns configuration and allowed extensions."""
    res = client.get("/api/v1/storage/status")
    assert res.status_code == 200
    data = res.json()
    assert "provider" in data
    assert ".pdf" in data["allowed_extensions"]
    assert ".docx" in data["allowed_extensions"]
    assert data["max_file_size_mb"] >= 10


def test_file_upload_and_download_flow(client):
    """Upload a file, retrieve it via download endpoint, and verify content match."""
    token, _ = _register_and_login(client, prefix="p16up")

    file_content = b"%PDF-1.4 Mock resume file binary content for testing"
    files = {
        "file": ("my_resume.pdf", io.BytesIO(file_content), "application/pdf")
    }

    # 1. Upload
    up_res = client.post("/api/v1/storage/upload", files=files, headers=_auth(token))
    assert up_res.status_code == 201, f"Upload failed: {up_res.text}"
    meta = up_res.json()
    assert meta["filename"] == "my_resume.pdf"
    assert "file_key" in meta
    assert meta["size_bytes"] == len(file_content)

    file_key = meta["file_key"]

    # 2. Download
    down_res = client.get(f"/api/v1/storage/download/{file_key}")
    assert down_res.status_code == 200
    assert down_res.content == file_content


def test_disallowed_extension_rejected(client):
    """Uploading executable or disallowed file extension returns 400."""
    token, _ = _register_and_login(client, prefix="p16bad")

    files = {
        "file": ("malware.exe", io.BytesIO(b"binary payload"), "application/octet-stream")
    }
    res = client.post("/api/v1/storage/upload", files=files, headers=_auth(token))
    assert res.status_code == 400
    assert "disallowed" in res.json()["detail"].lower()


def test_path_traversal_blocked(client):
    """Attempting directory traversal in file key download returns 400 or 404 safely."""
    res = client.get("/api/v1/storage/download/../../etc/passwd")
    assert res.status_code in [400, 404]


def test_project_zip_archive_export(client, db_session):
    """GET /storage/projects/{id}/zip packs all project files into a valid ZIP."""
    token, user_id = _register_and_login(client, prefix="p16zip")

    # 1. Create a project in DB
    proj = Project(
        user_id=user_id,
        title="Distributed Task Queue",
        slug="distributed-task-queue",
        description="High-performance Celery alternative in Python",
        category="Backend",
        difficulty="Advanced",
        estimated_hours=30,
        tech_stack=["Python", "Redis", "Docker"],
        features=["Distributed workers", "Dead letter queue"],
        resume_bullets=["Engineered task queue"],
        interview_talking_points=["Discussed Redis broker"],
        interview_qa=[]
    )
    db_session.add(proj)
    db_session.commit()
    db_session.refresh(proj)

    # 2. Add files
    f1 = ProjectFile(
        project_id=proj.id,
        file_path="README.md",
        content="# Distributed Task Queue\n\nRun with python main.py",
        language="markdown"
    )
    f2 = ProjectFile(
        project_id=proj.id,
        file_path="src/worker.py",
        content="import redis\ndef work(): pass",
        language="python"
    )
    db_session.add_all([f1, f2])
    db_session.commit()

    # 3. Request ZIP download
    zip_res = client.get(f"/api/v1/storage/projects/{proj.id}/zip", headers=_auth(token))
    assert zip_res.status_code == 200
    assert zip_res.headers["content-type"] == "application/zip"
    assert "attachment" in zip_res.headers["content-disposition"]

    # 4. Verify ZIP content integrity
    zip_bytes = io.BytesIO(zip_res.content)
    with zipfile.ZipFile(zip_bytes, "r") as zf:
        namelist = zf.namelist()
        assert "README.md" in namelist
        assert "src/worker.py" in namelist
        readme_content = zf.read("README.md").decode("utf-8")
        assert "Distributed Task Queue" in readme_content


def test_file_deletion_and_cross_user_guard(client):
    """File deletion removes file; user B is blocked from deleting user A's file."""
    token_a, user_a_id = _register_and_login(client, prefix="p16usera")
    token_b, _ = _register_and_login(client, prefix="p16userb")

    # Upload as User A
    files = {"file": ("notes.txt", io.BytesIO(b"Confidential notes"), "text/plain")}
    up_res = client.post("/api/v1/storage/upload", files=files, headers=_auth(token_a))
    assert up_res.status_code == 201
    file_key = up_res.json()["file_key"]

    # User B attempts to delete User A's file -> 403 Forbidden
    del_res_b = client.delete(f"/api/v1/storage/files/{file_key}", headers=_auth(token_b))
    assert del_res_b.status_code == 403

    # User A deletes their own file -> 200 OK
    del_res_a = client.delete(f"/api/v1/storage/files/{file_key}", headers=_auth(token_a))
    assert del_res_a.status_code == 200

    # Subsequent download returns 404 Not Found
    get_res = client.get(f"/api/v1/storage/download/{file_key}")
    assert get_res.status_code == 404

import pytest
from fastapi.testclient import TestClient

def test_phase5_project_generation_lifecycle_and_validation(client: TestClient):
    # 1. Register and authenticate user
    reg_res = client.post("/api/v1/auth/register", json={
        "email": "phase5_engineer@example.com",
        "password": "SecurePassword123!",
        "full_name": "Phase Five Architect"
    })
    assert reg_res.status_code == 201
    token = reg_res.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # 2. Generate a full-stack project
    gen_payload = {
        "title": "High-Throughput Analytics Gateway",
        "description": "Distributed API service with rate limiting and Redis caching",
        "category": "Backend",
        "difficulty": "Advanced",
        "target_skills": ["Python", "FastAPI", "Redis", "Docker", "Pytest"],
        "is_iot": False
    }
    gen_res = client.post("/api/v1/projects/generate", json=gen_payload, headers=auth_headers)
    assert gen_res.status_code == 201
    project = gen_res.json()
    assert project["title"] == "High-Throughput Analytics Gateway"
    assert project["category"] == "Backend"
    assert len(project["files"]) >= 3
    assert project["validation_status"] in ["VALIDATED", "WARNING"]
    assert "validation_report" in project
    project_id = project["id"]

    # Verify usage reflected in dashboard data
    dash_res = client.get("/api/v1/dashboard", headers=auth_headers)
    assert dash_res.status_code == 200
    assert dash_res.json()["activity"]["total_projects"] >= 1

    # 3. List user projects
    list_res = client.get("/api/v1/projects", headers=auth_headers)
    assert list_res.status_code == 200
    projects_list = list_res.json()
    assert len(projects_list) >= 1
    assert any(p["id"] == project_id for p in projects_list)

    # 4. Get single project by ID
    get_res = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_res.status_code == 200
    fetched_proj = get_res.json()
    assert fetched_proj["id"] == project_id
    assert len(fetched_proj["files"]) > 0

    first_file = fetched_proj["files"][0]
    file_id = first_file["id"]

    # 5. Read specific file content
    file_res = client.get(f"/api/v1/projects/{project_id}/files/{file_id}", headers=auth_headers)
    assert file_res.status_code == 200
    file_data = file_res.json()
    assert file_data["id"] == file_id
    assert "content" in file_data

    # 6. Update file content (test editor & version bump)
    original_content = file_data["content"]
    updated_content = original_content + "\n# Updated by Phase 5 automated test"
    update_res = client.put(
        f"/api/v1/projects/{project_id}/files/{file_id}",
        json={"content": updated_content},
        headers=auth_headers
    )
    assert update_res.status_code == 200
    updated_file_data = update_res.json()
    assert updated_file_data["content"] == updated_content

    # 7. Re-run multi-tier validation on the project
    val_res = client.post(f"/api/v1/projects/{project_id}/validate", headers=auth_headers)
    assert val_res.status_code == 200
    val_report = val_res.json()
    assert "structure_valid" in val_report
    assert "imports_valid" in val_report
    assert "secrets_detected" in val_report
    assert val_report["status"] in ["VALIDATED", "WARNING"]

    # 8. Test secret detection triggering FAILED status
    # Inject a dummy AWS access key into the file
    secret_payload = updated_content + '\nAWS_SECRET = "AKIAIOSFODNN7EXAMPLE12"'
    client.put(
        f"/api/v1/projects/{project_id}/files/{file_id}",
        json={"content": secret_payload},
        headers=auth_headers
    )
    val_secret_res = client.post(f"/api/v1/projects/{project_id}/validate", headers=auth_headers)
    assert val_secret_res.status_code == 200
    val_secret_report = val_secret_res.json()
    assert val_secret_report["secrets_detected"] >= 1
    assert val_secret_report["status"] == "FAILED"
    assert any("Security Alert" in err for err in val_secret_report["errors"])

    # 9. Delete project
    del_res = client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert del_res.status_code == 200

    # Verify project is gone
    get_del_res = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_del_res.status_code == 404

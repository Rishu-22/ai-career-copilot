"""
Phase 20 Test Suite — Deployment Packaging, PostgreSQL URL Normalization & Production Config.

Tests:
1. Deployment artifacts exist and contain required Netlify, Docker, and Render directives.
2. Environment template (.env.example) and DEPLOYMENT.md guide exist with required keys.
3. Database URL normalization converts postgres:// to postgresql:// for SQLAlchemy 2.0.
4. FRONTEND_URL automatically appends to CORS_ORIGINS without duplicates.
5. Production-ready /health endpoint responds cleanly.
"""

from pathlib import Path
from app.core.config import Settings, normalize_database_url

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_deployment_artifacts_exist():
    """Verify netlify.toml, Dockerfile, render.yaml, .env.example, and DEPLOYMENT.md exist."""
    netlify = REPO_ROOT / "frontend" / "netlify.toml"
    dockerfile = REPO_ROOT / "backend" / "Dockerfile"
    render_yaml = REPO_ROOT / "backend" / "render.yaml"
    env_example = REPO_ROOT / ".env.example"
    deploy_doc = REPO_ROOT / "DEPLOYMENT.md"
    next_config = REPO_ROOT / "frontend" / "next.config.mjs"

    for path in (netlify, dockerfile, render_yaml, env_example, deploy_doc, next_config):
        assert path.exists(), f"Missing deployment artifact: {path}"

    netlify_text = netlify.read_text(encoding="utf-8")
    assert 'command = "npm run build"' in netlify_text
    assert 'publish = ".next"' in netlify_text
    assert "@netlify/plugin-nextjs" in netlify_text

    docker_text = dockerfile.read_text(encoding="utf-8")
    assert "uvicorn app.main:app" in docker_text
    assert "alembic upgrade head" in docker_text
    assert "HEALTHCHECK" in docker_text

    render_text = render_yaml.read_text(encoding="utf-8")
    assert "ai-career-copilot-api" in render_text
    assert "ai-career-copilot-db" in render_text
    assert "healthCheckPath: /health" in render_text

    next_text = next_config.read_text(encoding="utf-8")
    assert "NEXT_PUBLIC_API_URL" in next_text


def test_env_example_and_deployment_docs():
    """Verify .env.example documents core backend & frontend variables."""
    env_text = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ("DATABASE_URL", "JWT_SECRET", "FRONTEND_URL", "NEXT_PUBLIC_API_URL", "GEMINI_API_KEY"):
        assert key in env_text

    doc_text = (REPO_ROOT / "DEPLOYMENT.md").read_text(encoding="utf-8")
    assert "PostgreSQL" in doc_text
    assert "Netlify" in doc_text
    assert "Render" in doc_text


def test_database_url_normalization():
    """normalize_database_url rewrites legacy postgres:// to postgresql://."""
    assert normalize_database_url("postgres://user:pass@host:5432/db") == "postgresql://user:pass@host:5432/db"
    assert normalize_database_url("postgresql://user:pass@host:5432/db") == "postgresql://user:pass@host:5432/db"
    assert normalize_database_url("sqlite:///./career_copilot.db") == "sqlite:///./career_copilot.db"

    s = Settings(DATABASE_URL="postgres://u:p@db.render.com:5432/app")
    assert s.DATABASE_URL == "postgresql://u:p@db.render.com:5432/app"


def test_frontend_url_cors_auto_append():
    """Setting FRONTEND_URL appends trimmed origin to CORS_ORIGINS."""
    s = Settings(FRONTEND_URL="https://career-copilot.netlify.app/")
    assert "https://career-copilot.netlify.app" in s.CORS_ORIGINS

    # No duplicate if already present
    s2 = Settings(
        FRONTEND_URL="https://career-copilot.netlify.app",
        CORS_ORIGINS=["http://localhost:3000", "https://career-copilot.netlify.app"],
    )
    assert s2.CORS_ORIGINS.count("https://career-copilot.netlify.app") == 1


def test_health_endpoint_ready_for_render(client):
    """Render health check /health returns HTTP 200 with healthy status."""
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

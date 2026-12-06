from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import time
import uuid
from app.core.config import settings
from app.core.database import get_db, Base, engine
import app.models  # noqa: F401 - ensure all SQLAlchemy models are registered
from app.core.rate_limiter import rate_limiter
from app.core.cache import response_cache
from app.core.audit_logger import audit_log_store
from app.core.db_indexes import get_db_diagnostics
from app.services.storage_service import get_storage_provider
from app.api import auth, profiles, dashboard, jobs, resumes, projects, github, interviews, roadmap, applications, knowledge, subscriptions, admin, security, storage, notifications, user_settings, performance, donations

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Production-Ready AI Career Copilot API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    if settings.SECURITY_HEADERS_ENABLED:
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none';"
    return response

# Rate Limiting Middleware
@app.middleware("http")
async def rate_limiting_middleware(request: Request, call_next):
    # Exempt non-API docs/health endpoints or explicit test bypass
    path = request.url.path
    exempt_paths = ["/health", "/", "/docs", "/redoc", "/openapi.json"]
    bypass = request.headers.get("X-Bypass-Rate-Limit", "").lower() == "true"

    if not settings.RATE_LIMIT_ENABLED or path in exempt_paths or bypass:
        return await call_next(request)

    # Determine limit tier based on route sensitivity
    if path.startswith("/api/v1/auth"):
        limit = settings.RATE_LIMIT_AUTH_PER_MINUTE
        bucket = "auth"
    else:
        limit = settings.RATE_LIMIT_DEFAULT_PER_MINUTE
        bucket = "api"

    client_ip = request.client.host if request.client else "unknown"
    key = f"{bucket}:{client_ip}"

    allowed, remaining, retry_after = rate_limiter.is_allowed(key, limit=limit, window_seconds=60)
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": f"Rate limit exceeded. Please wait {retry_after} seconds."},
            headers={
                "Retry-After": str(retry_after),
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
            }
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    return response

# Request Timing, Audit Logging & Diagnostic Middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start_time = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000.0
    process_time_s = duration_ms / 1000.0

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{process_time_s:.4f}s"

    client_ip = request.client.host if request.client else "unknown"
    audit_log_store.record(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
        client_ip=client_ip,
    )
    return response

# Root & Health Checks
@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    db_diag = get_db_diagnostics(db)
    storage_provider = get_storage_provider()
    overall_healthy = db_diag.get("status") == "connected"
    return {
        "status": "healthy" if overall_healthy else "degraded",
        "service": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
        "database": db_diag,
        "storage": {
            "provider": settings.STORAGE_PROVIDER,
            "backend": type(storage_provider).__name__,
            "status": "ready",
        },
        "cache": response_cache.stats(),
    }

@app.get("/", tags=["System"])
def root():
    return {
        "message": "Welcome to AI Career Copilot API",
        "docs": "/docs",
        "health": "/health"
    }

# Ensure all database tables exist on startup (safe & idempotent for SQLite and PostgreSQL)
Base.metadata.create_all(bind=engine)

# Include API v1 Routers
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(profiles.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(jobs.router, prefix=settings.API_V1_PREFIX)
app.include_router(resumes.router, prefix=settings.API_V1_PREFIX)
app.include_router(projects.router, prefix=settings.API_V1_PREFIX)
app.include_router(github.router, prefix=settings.API_V1_PREFIX)
app.include_router(interviews.router, prefix=settings.API_V1_PREFIX)
app.include_router(roadmap.router, prefix=settings.API_V1_PREFIX)
app.include_router(applications.router, prefix=settings.API_V1_PREFIX)
app.include_router(knowledge.router, prefix=settings.API_V1_PREFIX)
app.include_router(subscriptions.router, prefix=settings.API_V1_PREFIX)
app.include_router(admin.router, prefix=settings.API_V1_PREFIX)
app.include_router(security.router, prefix=settings.API_V1_PREFIX)
app.include_router(storage.router, prefix=settings.API_V1_PREFIX)
app.include_router(notifications.router, prefix=settings.API_V1_PREFIX)
app.include_router(user_settings.router, prefix=settings.API_V1_PREFIX)
app.include_router(performance.router, prefix=settings.API_V1_PREFIX)
app.include_router(donations.router, prefix=settings.API_V1_PREFIX)




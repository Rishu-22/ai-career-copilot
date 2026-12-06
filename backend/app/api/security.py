"""
FastAPI router for Phase 15: Security Audit & Sanitization Services.

Endpoints:
  GET    /security/audit           - Comprehensive security posture audit report
  POST   /security/sanitize        - Sanitize user-submitted text and report neutralized threats
  GET    /security/rate-limit-test - Dedicated test endpoint with 3-request threshold for verification
"""

from fastapi import APIRouter, HTTPException, Request, Response, status
from app.core.config import settings
from app.core.sanitizer import sanitize_text
from app.core.rate_limiter import rate_limiter
from app.schemas.security import SecurityAuditReport, SanitizeRequest, SanitizeResponse

router = APIRouter(prefix="/security", tags=["Security & Rate Limiting"])


@router.get("/audit", response_model=SecurityAuditReport)
def get_security_audit():
    """Retrieve security configuration and defensive headers audit report."""
    return SecurityAuditReport(
        status="hardened",
        rate_limiting_enabled=settings.RATE_LIMIT_ENABLED,
        security_headers_enabled=settings.SECURITY_HEADERS_ENABLED,
        jwt_algorithm=settings.JWT_ALGORITHM,
        access_token_expire_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        cors_allowed_origins=settings.CORS_ORIGINS,
        active_headers=[
            "X-Frame-Options",
            "X-Content-Type-Options",
            "X-XSS-Protection",
            "Referrer-Policy",
            "Strict-Transport-Security",
            "Permissions-Policy",
            "Content-Security-Policy",
        ],
        input_sanitization_active=True,
    )


@router.post("/sanitize", response_model=SanitizeResponse)
def sanitize_input_preview(payload: SanitizeRequest):
    """Sanitize raw text payload and flag whether malicious vectors were stripped."""
    cleaned = sanitize_text(payload.input_text)
    had_threats = cleaned != payload.input_text.strip()
    return SanitizeResponse(
        original=payload.input_text,
        sanitized=cleaned,
        threats_neutralized=had_threats,
    )


@router.get("/rate-limit-test")
def test_rate_limiting_endpoint(request: Request, response: Response):
    """
    Dedicated endpoint with a strict threshold of 3 requests per 60 seconds
    for automated rate limiting testing.
    """
    client_ip = request.client.host if request.client else "test_client"
    key = f"test_rate_limit:{client_ip}"
    allowed, remaining, retry_after = rate_limiter.is_allowed(key, limit=3, window_seconds=60)

    response.headers["X-RateLimit-Limit"] = "3"
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    if not allowed:
        response.headers["Retry-After"] = str(retry_after)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)}
        )

    return {
        "status": "ok",
        "remaining": remaining,
        "message": "Request allowed under rate limit"
    }

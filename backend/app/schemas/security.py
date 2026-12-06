"""
Pydantic schemas for Phase 15: Security Hardening & Rate Limiting.
"""

from pydantic import BaseModel
from typing import List, Dict, Any


class SecurityAuditReport(BaseModel):
    status: str
    rate_limiting_enabled: bool
    security_headers_enabled: bool
    jwt_algorithm: str
    access_token_expire_minutes: int
    cors_allowed_origins: List[str]
    active_headers: List[str]
    input_sanitization_active: bool


class SanitizeRequest(BaseModel):
    input_text: str


class SanitizeResponse(BaseModel):
    original: str
    sanitized: str
    threats_neutralized: bool

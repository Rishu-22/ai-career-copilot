"""
FastAPI router for Phase 19: Performance Metrics, Cache Management & Request Audit Logs.

Endpoints:
  GET  /performance/metrics       - Cache, latency, and database diagnostics
  GET  /performance/audit-logs    - Recent HTTP request audit trail (Admin only)
  POST /performance/cache/clear   - Flush response cache (Admin only)
  POST /performance/indexes/sync  - Ensure DB performance indexes exist (Admin only)
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.cache import response_cache
from app.core.audit_logger import audit_log_store
from app.core.db_indexes import ensure_performance_indexes, get_db_diagnostics
from app.api.deps import get_current_active_user, get_current_admin_user
from app.models.user import User
from app.schemas.performance import (
    PerformanceMetricsResponse,
    AuditLogListResponse,
    IndexProvisionResponse,
)

router = APIRouter(prefix="/performance", tags=["Performance & Audits"])


@router.get("/metrics", response_model=PerformanceMetricsResponse)
def get_performance_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Return live cache telemetry, request latency metrics, and DB diagnostics."""
    return PerformanceMetricsResponse(
        cache=response_cache.stats(),
        requests=audit_log_store.summary(),
        database=get_db_diagnostics(db),
    )


@router.get("/audit-logs", response_model=AuditLogListResponse)
def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=500),
    slow_only: bool = Query(default=False),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: Inspect recent HTTP request audit log entries."""
    entries = audit_log_store.recent(limit=limit, slow_only=slow_only)
    return AuditLogListResponse(
        total_buffered=len(entries),
        entries=entries,
    )


@router.post("/cache/clear")
def clear_response_cache(
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: Clear the in-memory response cache."""
    response_cache.clear()
    return {"message": "Response cache cleared successfully."}


@router.post("/indexes/sync", response_model=IndexProvisionResponse)
def sync_database_indexes(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: Idempotently create recommended performance indexes."""
    bind = db.get_bind()
    indexes = ensure_performance_indexes(bind)
    return IndexProvisionResponse(
        indexes_verified=indexes,
        count=len(indexes),
    )

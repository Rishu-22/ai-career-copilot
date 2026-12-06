"""
Pydantic schemas for Phase 19: Performance Telemetry, Cache Metrics & Audit Logs.
"""

from typing import Any, Dict, List
from pydantic import BaseModel


class CacheStatsOut(BaseModel):
    size: int
    max_size: int
    default_ttl_seconds: int
    hits: int
    misses: int
    evictions: int
    hit_rate_percent: float


class RequestLatencySummary(BaseModel):
    total_requests: int
    buffered_requests: int
    error_count: int
    slow_request_count: int
    slow_threshold_ms: float
    avg_duration_ms: float
    p95_duration_ms: float


class PerformanceMetricsResponse(BaseModel):
    cache: CacheStatsOut
    requests: RequestLatencySummary
    database: Dict[str, Any]


class AuditLogEntry(BaseModel):
    request_id: str
    method: str
    path: str
    status_code: int
    duration_ms: float
    slow: bool
    client_ip: str
    timestamp: str


class AuditLogListResponse(BaseModel):
    total_buffered: int
    entries: List[AuditLogEntry]


class IndexProvisionResponse(BaseModel):
    indexes_verified: List[str]
    count: int

"""
In-memory HTTP request audit log ring buffer & latency telemetry.
"""

from collections import deque
from datetime import datetime, timezone
import threading
from typing import Any, Deque, Dict, List


class AuditLogStore:
    """Thread-safe ring buffer for HTTP request audit logs and latency stats."""

    def __init__(self, max_entries: int = 500, slow_threshold_ms: float = 250.0):
        self.max_entries = max_entries
        self.slow_threshold_ms = slow_threshold_ms
        self._entries: Deque[Dict[str, Any]] = deque(maxlen=max_entries)
        self._lock = threading.RLock()
        self._total_requests = 0
        self._error_count = 0
        self._slow_count = 0

    def record(
        self,
        request_id: str,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        client_ip: str = "unknown",
    ) -> None:
        entry = {
            "request_id": request_id,
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": round(duration_ms, 2),
            "slow": duration_ms >= self.slow_threshold_ms,
            "client_ip": client_ip,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self._entries.append(entry)
            self._total_requests += 1
            if status_code >= 400:
                self._error_count += 1
            if duration_ms >= self.slow_threshold_ms:
                self._slow_count += 1

    def recent(self, limit: int = 50, slow_only: bool = False) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._entries)
        if slow_only:
            items = [item for item in items if item["slow"]]
        return list(reversed(items[-limit:]))

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            durations = sorted(item["duration_ms"] for item in self._entries)
            total_buffered = len(durations)
            avg_ms = round(sum(durations) / total_buffered, 2) if total_buffered else 0.0
            p95_idx = min(total_buffered - 1, int(total_buffered * 0.95)) if total_buffered else 0
            p95_ms = durations[p95_idx] if total_buffered else 0.0
            return {
                "total_requests": self._total_requests,
                "buffered_requests": total_buffered,
                "error_count": self._error_count,
                "slow_request_count": self._slow_count,
                "slow_threshold_ms": self.slow_threshold_ms,
                "avg_duration_ms": avg_ms,
                "p95_duration_ms": p95_ms,
            }

    def reset(self) -> None:
        with self._lock:
            self._entries.clear()
            self._total_requests = 0
            self._error_count = 0
            self._slow_count = 0


audit_log_store = AuditLogStore(max_entries=500, slow_threshold_ms=250.0)

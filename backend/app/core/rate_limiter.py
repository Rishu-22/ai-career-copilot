"""
Sliding-Window Rate Limiter for Phase 15.

Tracks client request counts across configurable time windows,
enforces rate limiting, and attaches standard rate limit headers:
- X-RateLimit-Limit
- X-RateLimit-Remaining
- X-RateLimit-Reset
- Retry-After (on HTTP 429)
"""

import time
import threading
from typing import Dict, List, Tuple
from app.core.config import settings


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding window rate limiter."""

    def __init__(self):
        self._lock = threading.Lock()
        # Key: (ip, bucket_name) -> list of timestamp floats
        self._records: Dict[str, List[float]] = {}

    def is_allowed(
        self,
        key: str,
        limit: int,
        window_seconds: int = 60
    ) -> Tuple[bool, int, int]:
        """
        Check if request is allowed under the given limit and window.
        Returns:
            (allowed: bool, remaining: int, retry_after: int)
        """
        now = time.time()
        window_start = now - window_seconds

        with self._lock:
            timestamps = self._records.get(key, [])
            # Evict timestamps outside current window
            valid_timestamps = [t for t in timestamps if t > window_start]

            if len(valid_timestamps) >= limit:
                # Calculate retry-after based on the oldest timestamp in window
                oldest = valid_timestamps[0]
                retry_after = max(1, int((oldest + window_seconds) - now))
                self._records[key] = valid_timestamps
                return False, 0, retry_after

            # Record this hit
            valid_timestamps.append(now)
            self._records[key] = valid_timestamps
            remaining = max(0, limit - len(valid_timestamps))
            return True, remaining, 0

    def reset(self):
        """Clear all records (used for test teardown)."""
        with self._lock:
            self._records.clear()


# Global singleton instance
rate_limiter = SlidingWindowRateLimiter()

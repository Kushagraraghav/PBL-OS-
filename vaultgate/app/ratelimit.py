"""Thread-safe sliding-window rate limiter for authentication endpoints."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Tracks request timestamps per (client_ip, bucket) over a rolling time window."""

    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int, int]:
        """Check and record an attempt.

        Returns (allowed, remaining, retry_after_seconds).
        """
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.max_attempts:
                retry_after = max(1, int(self.window_seconds - (now - q[0])) + 1)
                return False, 0, retry_after
            q.append(now)
            remaining = max(0, self.max_attempts - len(q))
            return True, remaining, 0

    def reset(self) -> None:
        """Clear all rate-limit buckets (used between isolated test cases)."""
        with self._lock:
            self._buckets.clear()

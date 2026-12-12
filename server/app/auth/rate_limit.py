"""A small in-process fixed-window rate limiter for the auth endpoints.

Not a substitute for a real edge limiter -- it is per-process and resets on
deploy -- but it turns "unlimited password guesses" into "a handful per minute",
which is the difference that matters for a login form.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from typing import Deque, Dict
from collections import deque


class RateLimiter:
    def __init__(self, *, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> bool:
        """Record an attempt. Returns ``False`` when the caller is over the limit."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] < cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


# Login: 10 attempts per 5 minutes per (ip, email). Generous for a typo-prone
# human, useless for a password spray.
login_limiter = RateLimiter(limit=10, window_seconds=300)

# Signup and resend both send email, so they are tighter.
signup_limiter = RateLimiter(limit=5, window_seconds=900)
resend_limiter = RateLimiter(limit=3, window_seconds=900)

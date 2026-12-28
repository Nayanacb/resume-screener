"""Small in-memory sliding-window rate limiter for sensitive endpoints.

Suitable for a single-process deployment (free-tier hosting). For multiple workers use a
shared store such as Redis instead.
"""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

_hits: dict[str, deque] = defaultdict(deque)
_lock = threading.Lock()


def rate_limit(scope: str):
    def dependency(request: Request) -> None:
        s = get_settings()
        if not s.RATE_LIMIT_ENABLED:
            return
        ip = request.client.host if request.client else "unknown"
        key, now = f"{scope}:{ip}", time.monotonic()
        with _lock:
            q = _hits[key]
            while q and now - q[0] > s.AUTH_RATE_WINDOW_SECONDS:
                q.popleft()
            if len(q) >= s.AUTH_RATE_LIMIT:
                raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please wait a minute and try again.")
            q.append(now)
    return dependency


def reset_rate_limits() -> None:
    with _lock:
        _hits.clear()

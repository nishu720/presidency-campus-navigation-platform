"""Thread-safe sliding-window in-memory rate limiter for authentication & reset endpoints."""

from collections import deque
import math
from threading import Lock
import time
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

from .config import get_settings


class SlidingWindowRateLimiter:
    """Bounded per-key sliding-window rate limiter safe for single-worker FastAPI."""

    def __init__(self, max_requests: int, window_seconds: int, max_keys: int = 10_000):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = Lock()

    def _prune(self, dq: Deque[float], cutoff: float) -> None:
        while dq and dq[0] <= cutoff:
            dq.popleft()

    def _evict_if_full(self, key: str, cutoff: float) -> None:
        if len(self._hits) >= self.max_keys and key not in self._hits:
            stale = [k for k, dq in self._hits.items() if not dq or dq[-1] <= cutoff]
            for k in stale[: len(stale) // 2 + 1]:
                del self._hits[k]
            if len(self._hits) >= self.max_keys:
                oldest_key = next(iter(self._hits))
                del self._hits[oldest_key]

    def _raise_if_limited(self, dq: Deque[float], now: float) -> None:
        if len(dq) >= self.max_requests:
            retry_after = max(1, math.ceil(dq[0] + self.window_seconds - now))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication requests. Please wait before trying again.",
                headers={"Retry-After": str(retry_after)},
            )

    def ensure_allowed(self, key: str) -> None:
        """Raise HTTP 429 if key already exceeded limit, without recording a hit."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            dq = self._hits.get(key)
            if not dq:
                return
            self._prune(dq, cutoff)
            self._raise_if_limited(dq, now)

    def record(self, key: str) -> None:
        """Record a hit (e.g. failed login attempt) without raising."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            self._evict_if_full(key, cutoff)
            dq = self._hits.setdefault(key, deque())
            self._prune(dq, cutoff)
            dq.append(now)

    def check(self, key: str) -> None:
        """Check limit and record hit atomically."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            self._evict_if_full(key, cutoff)
            dq = self._hits.setdefault(key, deque())
            self._prune(dq, cutoff)
            self._raise_if_limited(dq, now)
            dq.append(now)

    def reset_key(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


login_ip_limiter = SlidingWindowRateLimiter(max_requests=12, window_seconds=60)
login_fail_ident_limiter = SlidingWindowRateLimiter(max_requests=8, window_seconds=300)
register_ip_limiter = SlidingWindowRateLimiter(max_requests=6, window_seconds=300)
reset_req_ip_limiter = SlidingWindowRateLimiter(max_requests=6, window_seconds=300)
reset_req_ident_limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=300)
reset_confirm_ip_limiter = SlidingWindowRateLimiter(max_requests=8, window_seconds=300)


def extract_client_ip(request: Request) -> str:
    """Resolve client IP cleanly behind Render / reverse proxies when configured."""
    settings = get_settings()
    if settings.TRUST_PROXY_HEADERS:
        fwd = request.headers.get("x-forwarded-for", "").strip()
        if fwd:
            first_hop = fwd.split(",")[0].strip()
            if first_hop:
                return first_hop[:64]
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            return real_ip[:64]
    return (request.client.host if request.client and request.client.host else "unknown")[:64]


def reset_all_rate_limiters() -> None:
    """Reset in-memory limiter buckets (used in isolated automated tests)."""
    for limiter in (
        login_ip_limiter,
        login_fail_ident_limiter,
        register_ip_limiter,
        reset_req_ip_limiter,
        reset_req_ident_limiter,
        reset_confirm_ip_limiter,
    ):
        limiter.clear()

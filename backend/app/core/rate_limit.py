"""Redis-backed rate limiting (Module E — Security).

Implements a fixed-window counter per (key, endpoint) pair with an optional
per-account variant. Used to throttle login, registration, refresh and general
API traffic before it reaches the database or business logic.

All keys are scoped to the ``circuit:ratelimit:`` namespace so a single Redis
instance can be shared with other concerns.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from app.core.config import get_settings
from app.core.queue import QueueClient

logger = logging.getLogger("circuit.ratelimit")

NAMESPACE = "circuit:ratelimit:"


class RateLimitResult:
    """Outcome of a rate-limit check."""

    def __init__(
        self,
        *,
        allowed: bool,
        limit: int,
        remaining: int,
        reset_at: float,
        retry_after: int | None = None,
    ) -> None:
        self.allowed = allowed
        self.limit = limit
        self.remaining = max(0, remaining)
        self.reset_at = reset_at
        self.retry_after = retry_after

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "limit": self.limit,
            "remaining": self.remaining,
            "reset_at": self.reset_at,
            "retry_after": self.retry_after,
        }


class RateLimiter:
    """Fixed-window rate limiter backed by Redis."""

    def __init__(self, client: QueueClient | None = None) -> None:
        self._client = client or QueueClient(db=get_settings().redis_rate_limit_db)

    @property
    def client(self) -> Any:
        return self._client.client

    def check(
        self,
        *,
        key: str,
        limit: int,
        window_seconds: int = 60,
    ) -> RateLimitResult:
        """Increment the counter for ``key`` and return whether the request is allowed.

        ``key`` should already be namespaced by the caller (e.g.
        ``login:192.0.2.10`` or ``api:user:uuid``). The window is aligned to
        the epoch so all clients share window boundaries.
        """
        now = time.time()
        window_start = int(now // window_seconds) * window_seconds
        redis_key = f"{NAMESPACE}{key}:{window_start}"
        try:
            pipe = self.client.pipeline()
            pipe.incr(redis_key)
            pipe.expire(redis_key, window_seconds + 10)
            counts = pipe.execute()
            current = int(counts[0])
        except Exception:  # pragma: no cover - fail open when Redis is unavailable
            logger.exception(
                "rate_limit_redis_failed",
                extra={"event": "rate_limit_redis_failed", "key": key},
            )
            # Fail open: do not block traffic when the backing store is down.
            return RateLimitResult(
                allowed=True,
                limit=limit,
                remaining=limit,
                reset_at=now + window_seconds,
            )

        remaining = max(0, limit - current)
        reset_at = window_start + window_seconds
        allowed = current <= limit
        retry_after = int(reset_at - now) if not allowed else None
        return RateLimitResult(
            allowed=allowed,
            limit=limit,
            remaining=remaining,
            reset_at=reset_at,
            retry_after=retry_after,
        )

    def consume(
        self,
        *,
        key: str,
        limit: int,
        window_seconds: int = 60,
        cost: int = 1,
    ) -> RateLimitResult:
        """Consume ``cost`` units from the window and return the result."""
        now = time.time()
        window_start = int(now // window_seconds) * window_seconds
        redis_key = f"{NAMESPACE}{key}:{window_start}"
        try:
            pipe = self.client.pipeline()
            pipe.incrby(redis_key, cost)
            pipe.expire(redis_key, window_seconds + 10)
            counts = pipe.execute()
            current = int(counts[0])
        except Exception:  # pragma: no cover - fail open
            logger.exception(
                "rate_limit_consume_failed",
                extra={"event": "rate_limit_consume_failed", "key": key},
            )
            return RateLimitResult(
                allowed=True,
                limit=limit,
                remaining=limit,
                reset_at=now + window_seconds,
            )

        remaining = max(0, limit - current)
        reset_at = window_start + window_seconds
        allowed = current <= limit
        retry_after = int(reset_at - now) if not allowed else None
        return RateLimitResult(
            allowed=allowed,
            limit=limit,
            remaining=remaining,
            reset_at=reset_at,
            retry_after=retry_after,
        )

    def reset(self, *, key: str) -> int:
        """Remove all rate-limit state for ``key`` (used after successful auth)."""
        try:
            keys = self.client.client.keys(f"{NAMESPACE}{key}:*")
            if keys:
                return int(self.client.client.delete(*keys))
        except Exception:  # pragma: no cover - defensive
            logger.exception(
                "rate_limit_reset_failed",
                extra={"event": "rate_limit_reset_failed", "key": key},
            )
        return 0


# Convenience singletons keyed to settings.

_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter

"""Fixed-window rate limiter — Redis when configured, in-memory otherwise."""

from __future__ import annotations

import time
from collections import defaultdict

from app.core.config import get_settings

_BUCKETS: dict[str, tuple[float, int]] = defaultdict(lambda: (0.0, 0))
_redis_client = None
_redis_checked = False


def _memory_hit(key: str, limit: int, window_seconds: int) -> bool:
    now = time.monotonic()
    start, count = _BUCKETS[key]
    if now - start >= window_seconds:
        _BUCKETS[key] = (now, 1)
        return True
    if count >= limit:
        return False
    _BUCKETS[key] = (start, count + 1)
    return True


def _get_redis():
    global _redis_client, _redis_checked
    if _redis_checked:
        return _redis_client
    _redis_checked = True
    url = get_settings().redis_url
    if not url:
        return None
    try:
        import redis

        _redis_client = redis.from_url(url, decode_responses=True)
        _redis_client.ping()
    except Exception:
        _redis_client = None
    return _redis_client


async def hit(key: str, limit: int, window_seconds: int) -> bool:
    """Record a hit. Return True if allowed, False if rate limit exceeded."""
    client = _get_redis()
    if client is None:
        return _memory_hit(key, limit, window_seconds)
    try:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window_seconds, nx=True)
        count, _ = pipe.execute()
        return int(count) <= limit
    except Exception:
        return _memory_hit(key, limit, window_seconds)


def reset() -> None:
    """Clear in-memory counters (tests)."""
    _BUCKETS.clear()

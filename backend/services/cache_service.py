"""Graceful Redis caching & rate-limiting client (falls back cleanly to PostgreSQL if offline)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_REDIS_URL = "redis://127.0.0.1:6379/0"
_redis_client = None
_UNAVAILABLE_UNTIL = 0.0
_COOLDOWN_S = 10.0


def _get_client(respect_cooldown: bool = True):
    """Return a reusable Redis client, or None if unavailable or in offline cooldown."""
    global _redis_client
    if respect_cooldown and time.monotonic() < _UNAVAILABLE_UNTIL:
        return None
    if _redis_client is not None:
        return _redis_client
    try:
        import redis  # type: ignore

        url = os.getenv("REDIS_URL") or DEFAULT_REDIS_URL
        _redis_client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=0.35,
            socket_timeout=0.35,
            health_check_interval=30,
        )
        return _redis_client
    except Exception:
        return None


def _mark_unavailable() -> None:
    global _UNAVAILABLE_UNTIL
    _UNAVAILABLE_UNTIL = time.monotonic() + _COOLDOWN_S


def cache_get_json(key: str) -> Any | None:
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception:
        _mark_unavailable()
        return None


def cache_set_json(key: str, value: Any, ttl_s: int = 300) -> bool:
    client = _get_client()
    if client is None:
        return False
    try:
        serialized = json.dumps(value, ensure_ascii=False, default=str)
        client.setex(key, max(1, int(ttl_s)), serialized)
        return True
    except Exception:
        _mark_unavailable()
        return False


def cache_delete(*keys: str) -> None:
    if not keys:
        return
    client = _get_client()
    if client is None:
        return
    try:
        client.delete(*keys)
    except Exception:
        _mark_unavailable()


def cache_incr_with_ttl(key: str, ttl_s: int = 86400) -> int | None:
    """Atomically increment a Redis counter and ensure expiry TTL. Returns None if Redis unavailable."""
    client = _get_client()
    if client is None:
        return None
    try:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, max(1, int(ttl_s)), nx=True)
        res = pipe.execute()
        return int(res[0])
    except Exception:
        _mark_unavailable()
        return None


def check_redis_health() -> dict[str, Any]:
    global _UNAVAILABLE_UNTIL
    client = _get_client(respect_cooldown=False)
    url = os.getenv("REDIS_URL") or DEFAULT_REDIS_URL
    if client is None:
        return {"reachable": False, "url": url, "error": "redis client unavailable"}
    try:
        ok = bool(client.ping())
        if ok:
            _UNAVAILABLE_UNTIL = 0.0
        return {"reachable": ok, "url": url}
    except Exception as exc:
        _mark_unavailable()
        return {"reachable": False, "url": url, "error": str(exc)[:120]}

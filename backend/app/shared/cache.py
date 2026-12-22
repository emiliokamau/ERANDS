"""Shared Redis client and cache helper with graceful fallback."""

import logging
from functools import lru_cache
from typing import Protocol

import redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class CacheBackend(Protocol):
    """Minimal cache interface for namespaced get/set/delete operations."""

    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str, ttl_seconds: int) -> bool: ...

    def delete(self, key: str) -> bool: ...


@lru_cache(maxsize=1)
def get_redis_client() -> redis.Redis:
    """Return a shared Redis client configured from REDIS_URL."""
    settings = get_settings()
    return redis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1.0,
        socket_timeout=1.0,
    )


class RedisCache:
    """Shared Redis cache wrapper that fails gracefully on Redis errors."""

    def __init__(self, client: redis.Redis | None = None) -> None:
        self._client = client

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            self._client = get_redis_client()
        return self._client

    def get(self, key: str) -> str | None:
        """Fetch a cached string value, returning None on miss or Redis failure."""
        try:
            return self.client.get(key)
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Redis cache GET failed for key %s: %s", key, type(exc).__name__)
            return None

    def set(self, key: str, value: str, ttl_seconds: int) -> bool:
        """Store a string value with TTL, returning False on Redis failure."""
        try:
            self.client.setex(name=key, time=ttl_seconds, value=value)
            return True
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Redis cache SET failed for key %s: %s", key, type(exc).__name__)
            return False

    def delete(self, key: str) -> bool:
        """Delete a cached key, returning False on Redis failure."""
        try:
            self.client.delete(key)
            return True
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Redis cache DELETE failed for key %s: %s", key, type(exc).__name__)
            return False


def get_cache() -> CacheBackend:
    """FastAPI dependency returning the shared Redis cache helper."""
    return RedisCache()

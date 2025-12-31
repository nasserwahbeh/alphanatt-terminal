"""Simple in-memory response caching for expensive endpoints."""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from functools import wraps
from constants import CACHE_TTL_SECONDS


class ResponseCache:
    """Simple in-memory cache with TTL support."""

    def __init__(self, default_ttl: int = CACHE_TTL_SECONDS):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired."""
        if key not in self._cache:
            return None

        entry = self._cache[key]
        now = datetime.now(timezone.utc).timestamp()

        if now - entry["ts"] > entry["ttl"]:
            del self._cache[key]
            return None

        return entry["data"]

    def set(self, key: str, data: Any, ttl: Optional[int] = None) -> None:
        """Store value in cache with TTL."""
        self._cache[key] = {
            "data": data,
            "ts": datetime.now(timezone.utc).timestamp(),
            "ttl": ttl or self._default_ttl,
        }

    def clear(self) -> None:
        """Clear all cached entries."""
        self._cache.clear()

    def stats(self) -> Dict[str, Any]:
        """Return cache statistics."""
        now = datetime.now(timezone.utc).timestamp()
        valid = sum(1 for e in self._cache.values() if now - e["ts"] <= e["ttl"])
        return {
            "total_entries": len(self._cache),
            "valid_entries": valid,
            "expired_entries": len(self._cache) - valid,
        }


# Global cache instance
cache = ResponseCache()


def cached(ttl: int = CACHE_TTL_SECONDS, key_prefix: str = ""):
    """Decorator to cache endpoint responses.

    Args:
        ttl: Time-to-live in seconds
        key_prefix: Prefix for cache key (defaults to function name)

    Usage:
        @cached(ttl=300)
        async def expensive_endpoint(param: str):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Build cache key from function name and arguments
            prefix = key_prefix or func.__name__
            key_parts = [prefix] + [str(v) for v in kwargs.values()]
            cache_key = ":".join(key_parts)

            # Check cache
            cached_data = cache.get(cache_key)
            if cached_data is not None:
                return cached_data

            # Execute function and cache result
            result = await func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            return result

        return wrapper
    return decorator

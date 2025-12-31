"""Tests for the caching module."""
import pytest
import time
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from cache import ResponseCache, cache


class TestResponseCache:
    """Tests for ResponseCache class."""

    def test_get_nonexistent_key(self):
        """Getting a non-existent key returns None."""
        c = ResponseCache()
        assert c.get("nonexistent") is None

    def test_set_and_get(self):
        """Setting and getting a value works."""
        c = ResponseCache()
        c.set("key1", {"value": 42})
        result = c.get("key1")
        assert result == {"value": 42}

    def test_ttl_expiration(self):
        """Values expire after TTL."""
        c = ResponseCache(default_ttl=1)
        c.set("key2", "value", ttl=1)
        assert c.get("key2") == "value"

        time.sleep(1.1)
        assert c.get("key2") is None

    def test_clear(self):
        """Clear removes all entries."""
        c = ResponseCache()
        c.set("a", 1)
        c.set("b", 2)
        c.clear()
        assert c.get("a") is None
        assert c.get("b") is None

    def test_stats(self):
        """Stats returns correct counts."""
        c = ResponseCache(default_ttl=1)
        c.set("valid", "data", ttl=3600)
        c.set("expired", "data", ttl=0)

        stats = c.stats()
        assert stats["total_entries"] == 2
        assert stats["valid_entries"] == 1
        assert stats["expired_entries"] == 1

    def test_custom_ttl(self):
        """Custom TTL per entry works."""
        c = ResponseCache(default_ttl=3600)
        c.set("short", "data", ttl=1)
        c.set("long", "data", ttl=3600)

        time.sleep(1.1)
        assert c.get("short") is None
        assert c.get("long") == "data"


class TestGlobalCache:
    """Tests for global cache instance."""

    def test_global_cache_exists(self):
        """Global cache instance is available."""
        assert cache is not None
        assert isinstance(cache, ResponseCache)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

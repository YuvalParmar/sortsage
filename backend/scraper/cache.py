"""Cache for scraper results with TTL support."""
import time
from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta


class ScraperCache:
    """Simple in-memory cache for scraper results with TTL."""

    def __init__(self, default_ttl: int = 86400):
        """Initialize cache with default TTL in seconds (default: 24 hours)."""
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._timestamps: Dict[str, float] = {}
        self.default_ttl = default_ttl

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Get cached value if not expired.

        Args:
            key: Cache key

        Returns:
            Cached value or None if expired/missing
        """
        if key not in self._cache:
            return None

        if key not in self._timestamps:
            return None

        age = time.time() - self._timestamps[key]
        if age > self.default_ttl:
            # Expired, remove
            self.invalidate(key)
            return None

        return self._cache[key]

    def set(self, key: str, value: Dict[str, Any], ttl: Optional[int] = None) -> None:
        """Set cached value with TTL.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if None)
        """
        self._cache[key] = value
        self._timestamps[key] = time.time()

        if ttl is not None:
            self.default_ttl = ttl  # Override default for this key

    def invalidate(self, key: str) -> None:
        """Remove cached value."""
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)

    def clear(self) -> None:
        """Clear all cached values."""
        self._cache.clear()
        self._timestamps.clear()

    def get_age(self, key: str) -> Optional[float]:
        """Get age of cached value in seconds.

        Args:
            key: Cache key

        Returns:
            Age in seconds, or None if not cached/expired
        """
        if key not in self._timestamps:
            return None
        return time.time() - self._timestamps[key]


# Global instance for the package
_default_cache = ScraperCache()

def get_cache() -> ScraperCache:
    """Get the global cache instance."""
    return _default_cache


def cache_result(key: str, ttl: Optional[int] = None):
    """Decorator to cache scraper function results.

    Args:
        key: Cache key (can be format string with args)
        ttl: Override default TTL

    Returns:
        Decorated function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Build cache key from function name and args
            cache_key = key
            if "{args}" in key:
                cache_key = key.format(args=args, kwargs=kwargs)
            elif "{func}" in key:
                cache_key = key.replace("{func}", func.__name__)

            # Try to get from cache
            cached = _default_cache.get(cache_key)
            if cached is not None:
                return cached

            # Execute function
            result = func(*args, **kwargs)

            # Cache result
            _default_cache.set(cache_key, result, ttl)

            return result
        return wrapper
    return decorator

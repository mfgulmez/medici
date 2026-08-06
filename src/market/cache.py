import time
import threading
from typing import Any, Optional


class MarketCache:
    """In-memory TTL cache for market data with thread safety."""

    def __init__(self, default_ttl: int = 900):
        self._cache: dict[
            str, tuple[Any, float]
        ] = {}  # key -> (value, expiry_timestamp)
        self.default_ttl = default_ttl
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired."""
        with self._lock:
            if key in self._cache:
                value, expiry = self._cache[key]
                if time.time() < expiry:
                    return value
                else:
                    del self._cache[key]
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set cached value with TTL."""
        actual_ttl = ttl if ttl is not None else self.default_ttl
        with self._lock:
            self._cache[key] = (value, time.time() + actual_ttl)

    def invalidate(self, key: str) -> None:
        """Remove a cached entry."""
        with self._lock:
            self._cache.pop(key, None)

    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()

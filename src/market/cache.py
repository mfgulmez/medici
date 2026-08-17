import json
import logging
import os
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

import importlib
import importlib.util

_redis_spec = importlib.util.find_spec("redis")

_redis_module: Any
if _redis_spec is not None:
    _redis_module = importlib.import_module("redis")
else:
    _redis_module = None

redis: Any = _redis_module


class MarketCache:
    """Hybrid distributed Redis and in-memory TTL cache for market data.

    If Redis is available and configured (via redis_url or env REDIS_URL),
    reads and writes check Redis first. If Redis fails or is unconfigured,
    it gracefully falls back to local in-memory TTL cache.
    """

    def __init__(
        self,
        default_ttl: int = 900,
        redis_url: str | None = None,
        redis_password: str | None = None,
        enabled: bool = True,
        redis_client: Any | None = None,
    ):
        self.default_ttl = default_ttl
        self.enabled = enabled
        self._local_cache: dict[
            str, tuple[Any, float]
        ] = {}  # key -> (value, expiry_timestamp)
        self._lock = threading.Lock()
        self._redis_client: Any | None = None

        if self.enabled and redis is not None:
            if redis_client is not None:
                self._redis_client = redis_client
                try:
                    self._redis_client.ping()
                    logger.info("MarketCache connected to injected Redis client")
                except redis.RedisError as e:
                    logger.warning(
                        f"Injected Redis connection unavailable ({e}). Falling back to in-memory TTL cache."
                    )
                    self._redis_client = None
            else:
                url = redis_url or os.getenv("REDIS_URL")
                password = redis_password or os.getenv("REDIS_PASSWORD") or None
                if url:
                    try:
                        self._redis_client = redis.Redis.from_url(
                            url,
                            password=password,
                            socket_timeout=2.0,
                            socket_connect_timeout=2.0,
                            decode_responses=True,
                        )
                        self._redis_client.ping()
                        logger.info(f"MarketCache connected to Redis at {url}")
                    except redis.RedisError as e:
                        logger.warning(
                            f"Redis connection unavailable for MarketCache ({e}). Falling back to in-memory TTL cache."
                        )
                        self._redis_client = None

    def get(self, key: str) -> Any | None:
        """Get cached value from Redis or local in-memory cache if not expired."""
        if self._redis_client is not None:
            try:
                raw_val = self._redis_client.get(f"market:cache:{key}")
                if raw_val is not None:
                    return json.loads(raw_val)
            except (redis.RedisError if redis else Exception) as e:
                logger.debug(
                    f"Redis cache get error for {key}: {e}. Checking local cache."
                )

        with self._lock:
            if key in self._local_cache:
                value, expiry = self._local_cache[key]
                if time.time() < expiry:
                    return value
                else:
                    del self._local_cache[key]
            return None

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Set cached value in Redis and local in-memory cache with TTL."""
        actual_ttl = ttl if ttl is not None else self.default_ttl

        if self._redis_client is not None:
            try:
                serialized = json.dumps(value, default=str)
                self._redis_client.setex(f"market:cache:{key}", actual_ttl, serialized)
            except (redis.RedisError if redis else Exception) as e:
                logger.debug(f"Redis cache set error for {key}: {e}.")

        with self._lock:
            self._local_cache[key] = (value, time.time() + actual_ttl)

    def invalidate(self, key: str) -> None:
        """Remove a cached entry from both Redis and local memory."""
        if self._redis_client is not None:
            try:
                self._redis_client.delete(f"market:cache:{key}")
            except (redis.RedisError if redis else Exception) as e:
                logger.debug(f"Redis cache delete error for {key}: {e}.")

        with self._lock:
            self._local_cache.pop(key, None)

    def clear(self) -> None:
        """Clear all cache entries."""
        if self._redis_client is not None:
            try:
                keys = self._redis_client.keys("market:cache:*")
                if keys:
                    self._redis_client.delete(*keys)
            except (redis.RedisError if redis else Exception) as e:
                logger.debug(f"Redis cache clear error: {e}.")

        with self._lock:
            self._local_cache.clear()

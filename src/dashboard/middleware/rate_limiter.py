import importlib
import importlib.util
import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

_redis_spec = importlib.util.find_spec("redis")

_redis_module: Any
if _redis_spec is not None:
    _redis_module = importlib.import_module("redis")
else:
    _redis_module = None


class RedisRateLimiter:
    """Redis-backed sliding window rate limiter with in-memory fallback.

    Tracks request counts per IP/route using Redis sliding window timestamps
    or local dictionary timestamps if Redis is unavailable.
    """

    HEAVY_PATHS = (
        "/api/backtest/run",
        "/api/v1/backtest/run",
        "/api/optimize/run",
        "/api/v1/optimize/run",
        "/api/sync/browser",
        "/api/v1/sync/browser",
        "/api/kap/check",
        "/api/v1/kap/check",
    )

    _MAX_LOCAL_KEYS = 5000

    def __init__(
        self,
        max_requests: int = 10,
        window_seconds: int = 60,
        redis_url: str | None = None,
        redis_password: str | None = None,
    ):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._local_limits: dict[str, list[float]] = {}
        self._redis_client: Any | None = None

        if _redis_module is not None:
            url = redis_url or os.getenv("REDIS_URL")
            password = redis_password or os.getenv("REDIS_PASSWORD") or None
            if url:
                try:
                    self._redis_client = _redis_module.Redis.from_url(
                        url,
                        password=password,
                        socket_timeout=2.0,
                        socket_connect_timeout=2.0,
                        decode_responses=True,
                    )
                    self._redis_client.ping()
                    logger.info("RedisRateLimiter connected to Redis.")
                except Exception as e:
                    logger.warning(
                        f"Redis connection unavailable for RateLimiter ({e}). Falling back to local rate limiting."
                    )
                    self._redis_client = None

    def _prune_local_limits(self, now: float) -> None:
        """Prune expired and oldest entries from in-memory fallback store."""
        expired_keys = []
        for key, attempts in list(self._local_limits.items()):
            valid_attempts = [a for a in attempts if now - a < self.window_seconds]
            if valid_attempts:
                self._local_limits[key] = valid_attempts
            else:
                expired_keys.append(key)
        for key in expired_keys:
            self._local_limits.pop(key, None)
        if len(self._local_limits) > self._MAX_LOCAL_KEYS:
            excess = len(self._local_limits) - self._MAX_LOCAL_KEYS
            for key in list(self._local_limits.keys())[:excess]:
                self._local_limits.pop(key, None)

    def is_rate_limited(self, client_ip: str, path: str) -> bool:
        """Check if request exceeds rate limit for heavy endpoints."""
        if path not in self.HEAVY_PATHS or not client_ip:
            return False

        key = f"ratelimit:{client_ip}:{path}"
        now = time.time()

        # Try Redis sliding window counter
        if self._redis_client is not None:
            try:
                pipe = self._redis_client.pipeline()
                pipe.zremrangebyscore(key, 0, now - self.window_seconds)
                pipe.zcard(key)
                pipe.zadd(key, {str(now): now})
                pipe.expire(key, self.window_seconds + 5)
                results = pipe.execute()
                current_count = results[1]
                return bool(current_count >= self.max_requests)
            except Exception as e:
                logger.debug(
                    f"Redis rate limiter error: {e}. Falling back to local memory check."
                )

        # Fallback to local memory sliding window
        self._prune_local_limits(now)
        local_key = f"{client_ip}:{path}"
        attempts = [
            a
            for a in self._local_limits.get(local_key, [])
            if now - a < self.window_seconds
        ]
        self._local_limits[local_key] = attempts
        if len(attempts) >= self.max_requests:
            return True
        self._local_limits[local_key].append(now)
        return False


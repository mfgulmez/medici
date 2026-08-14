import time
import pytest
from src.market.cache import MarketCache
from src.dashboard.middleware.rate_limiter import RedisRateLimiter


def test_market_cache_in_memory_fallback():
    # Cache initialized without active redis connection should fall back to memory
    cache = MarketCache(default_ttl=5, redis_url=None, enabled=True)
    assert cache._redis_client is None

    cache.set("TEST_ASSET", {"price": 100.5})
    val = cache.get("TEST_ASSET")
    assert val == {"price": 100.5}

    cache.invalidate("TEST_ASSET")
    assert cache.get("TEST_ASSET") is None

    cache.set("TEMP_KEY", "value")
    cache.clear()
    assert cache.get("TEMP_KEY") is None


def test_redis_rate_limiter_local_fallback():
    limiter = RedisRateLimiter(max_requests=2, window_seconds=60, redis_url=None)
    ip = "127.0.0.1"
    path = "/api/v1/backtest/run"

    assert not limiter.is_rate_limited(ip, path)
    assert not limiter.is_rate_limited(ip, path)
    # Third request should exceed max_requests=2
    assert limiter.is_rate_limited(ip, path)

    # Standard non-heavy path should not be limited
    assert not limiter.is_rate_limited(ip, "/api/v1/health")

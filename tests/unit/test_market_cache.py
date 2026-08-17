import time
from unittest.mock import MagicMock, patch

from src.market.cache import MarketCache


def test_cache_init_no_redis():
    cache = MarketCache(redis_url=None)
    assert cache._redis_client is None
    assert cache._local_cache == {}


@patch("src.market.cache.redis")
def test_cache_init_with_redis(mock_redis):
    # Mock redis so it doesn't really connect
    mock_redis.Redis.return_value = MagicMock()
    cache = MarketCache(redis_url="redis://localhost:6379/0")
    assert cache._redis_client is not None


def test_cache_local_set_get():
    cache = MarketCache(redis_url=None)
    cache.set("test_key", {"data": 123}, ttl=60)

    val = cache.get("test_key")
    assert val == {"data": 123}


def test_cache_local_expiry():
    cache = MarketCache(redis_url=None)
    cache.set("test_key", {"data": 123}, ttl=0.1)

    time.sleep(0.2)
    val = cache.get("test_key")
    assert val is None


@patch("src.market.cache.redis")
def test_cache_redis_set_get(mock_redis):
    mock_client = MagicMock()
    mock_client.get.return_value = '{"data": 123}'

    cache = MarketCache(redis_url="redis://localhost:6379/0", redis_client=mock_client)

    # Test set
    cache.set("test_key", {"data": 123}, ttl=60)
    mock_client.setex.assert_called_once()

    # Test get
    val = cache.get("test_key")
    assert val == {"data": 123}


def test_cache_clear():
    cache = MarketCache(redis_url=None)
    cache.set("k1", 1)
    cache.set("k2", 2)
    cache.clear()
    assert cache.get("k1") is None
    assert cache.get("k2") is None


@patch("src.market.cache.redis")
def test_cache_redis_errors(mock_redis):
    import redis

    mock_redis.RedisError = redis.RedisError
    mock_client = MagicMock()
    # Mocking all methods to throw RedisError
    mock_client.get.side_effect = redis.RedisError("get fail")
    mock_client.setex.side_effect = redis.RedisError("set fail")
    mock_client.delete.side_effect = redis.RedisError("delete fail")
    mock_client.keys.side_effect = redis.RedisError("keys fail")
    mock_client.ping.side_effect = redis.RedisError("ping fail")

    # Injected redis client ping error fallback
    cache = MarketCache(redis_url="redis://test", redis_client=mock_client)
    assert cache._redis_client is None

    # URL connection error
    mock_redis.Redis.from_url.side_effect = redis.RedisError("url fail")
    cache = MarketCache(redis_url="redis://localhost")
    assert cache._redis_client is None

    # Mock connection success but operation failure
    mock_redis.Redis.from_url.side_effect = None
    mock_redis.Redis.from_url.return_value = mock_client
    cache = MarketCache(redis_url="redis://localhost")

    cache.set("k1", 1)  # should hit RedisError and fallback to local
    val = cache.get("k1")  # should hit RedisError and fallback to local
    assert val == 1

    cache.invalidate("k1")  # should hit RedisError and fallback
    cache.clear()  # should hit RedisError and fallback


def test_cache_redis_none():
    import src.market.cache

    original_redis = src.market.cache.redis
    src.market.cache.redis = None
    cache = MarketCache(redis_url="redis://localhost")
    assert cache._redis_client is None
    src.market.cache.redis = original_redis

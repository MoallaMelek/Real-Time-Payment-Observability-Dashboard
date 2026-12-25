import unittest
from unittest.mock import AsyncMock
from app.cache.redis_cache import RedisCache
from app.cache.runtime_status import RedisRuntimeStatus


class RedisHealthTests(unittest.IsolatedAsyncioTestCase):
    async def test_ping_failure_updates_status_and_recovery(self):
        redis = AsyncMock()
        redis.ping.side_effect = [ConnectionError("offline"), False, True]
        status = RedisRuntimeStatus.online(1)
        cache = RedisCache(redis, status)
        with self.assertRaises(ConnectionError):
            await cache.ping()
        self.assertFalse(status.available)
        self.assertFalse(await cache.ping())
        self.assertFalse(status.available)
        self.assertTrue(await cache.ping())
        self.assertTrue(status.available)

    async def test_invalid_encoding_is_not_connection_failure(self):
        redis = AsyncMock()
        redis.get.side_effect = UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid")
        status = RedisRuntimeStatus.connection_failed()
        cache = RedisCache(redis, status)
        self.assertIsNone(await cache.get("sample"))
        self.assertTrue(status.available)

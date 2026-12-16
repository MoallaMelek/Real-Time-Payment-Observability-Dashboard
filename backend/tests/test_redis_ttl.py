import unittest
from unittest.mock import AsyncMock

from app.cache.redis_cache import RedisCache


class RedisTTLTests(unittest.IsolatedAsyncioTestCase):
    async def test_nonpositive_ttl_removes_existing_value(self):
        for ttl in (0, -1):
            client = AsyncMock()
            await RedisCache(client).set("key", "value", ttl)
            client.delete.assert_awaited_once_with("key")
            client.set.assert_not_awaited()

    async def test_positive_and_unspecified_ttl_are_distinct(self):
        client = AsyncMock()
        cache = RedisCache(client)
        await cache.set("temporary", 0, 5)
        client.set.assert_awaited_with("temporary", "0", ex=5)
        await cache.set("persistent", False)
        client.set.assert_awaited_with("persistent", "false")

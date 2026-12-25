import unittest
from app.services.kpi_cache import InMemoryKpiCache, RedisKpiCache
from unittest.mock import AsyncMock

class KpiCacheShutdownTests(unittest.IsolatedAsyncioTestCase):
    async def test_close_releases_snapshot_and_is_repeatable(self):
        cache = InMemoryKpiCache()
        await cache.store_snapshot({'sample': 1})
        await cache.close()
        await cache.close()
        self.assertIsNone(await cache.load_snapshot())

    async def test_redis_close_releases_fallback_even_when_backend_fails(self):
        backend = AsyncMock()
        backend.get.return_value = None
        backend.close.side_effect = RuntimeError("close failed")
        cache = RedisKpiCache(backend)
        await cache.store_snapshot({"sample": 1})
        self.assertEqual(await cache.load_snapshot(), {"sample": 1})
        with self.assertRaises(RuntimeError):
            await cache.close()
        self.assertIsNone(await cache.load_snapshot())

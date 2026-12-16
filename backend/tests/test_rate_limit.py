import unittest
from unittest.mock import patch

from starlette.requests import Request
from starlette.responses import Response

from app.security.rate_limit import SimpleRateLimitMiddleware


def request(host):
    return Request({"type": "http", "client": (host, 12345)})


async def respond(_request):
    return Response(status_code=200)


class RateLimitTests(unittest.IsolatedAsyncioTestCase):
    async def test_sweep_releases_inactive_clients_but_retains_active_windows(self):
        middleware = SimpleRateLimitMiddleware(None, enabled=True, requests_per_minute=1)
        with patch("app.security.rate_limit.time.monotonic", return_value=100):
            await middleware.dispatch(request("expired"), respond)
        with patch("app.security.rate_limit.time.monotonic", return_value=150):
            await middleware.dispatch(request("active"), respond)
        with patch("app.security.rate_limit.time.monotonic", return_value=160):
            denied = await middleware.dispatch(request("active"), respond)
            self.assertEqual(denied.status_code, 429)
            self.assertNotIn("expired", middleware._hits)
            self.assertIn("active", middleware._hits)

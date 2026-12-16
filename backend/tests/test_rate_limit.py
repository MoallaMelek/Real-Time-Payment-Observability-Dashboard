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

    async def test_retry_after_reports_time_until_first_slot_expires(self):
        middleware = SimpleRateLimitMiddleware(None, enabled=True, requests_per_minute=1)
        with patch("app.security.rate_limit.time.monotonic", return_value=100.25):
            await middleware.dispatch(request("client"), respond)
        with patch("app.security.rate_limit.time.monotonic", return_value=125.5):
            response = await middleware.dispatch(request("client"), respond)
            self.assertEqual(response.status_code, 429)
            self.assertEqual(response.headers["Retry-After"], "35")
        with patch("app.security.rate_limit.time.monotonic", return_value=160.25):
            self.assertEqual((await middleware.dispatch(request("client"), respond)).status_code, 200)

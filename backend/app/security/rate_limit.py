import time
from math import ceil
from collections import defaultdict, deque
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class SimpleRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, enabled: bool, requests_per_minute: int) -> None:
        super().__init__(app)
        self.enabled = enabled
        self.requests_per_minute = requests_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._last_cleanup: float | None = None

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not self.enabled:
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        # Stale clients that never return would otherwise remain in memory forever.
        if self._last_cleanup is None or now - self._last_cleanup >= 60:
            for host, history in list(self._hits.items()):
                if not history or history[-1] <= now - 60:
                    del self._hits[host]
            self._last_cleanup = now
        hits = self._hits[client]
        while hits and hits[0] <= now - 60:
            hits.popleft()

        if len(hits) >= self.requests_per_minute:
            retry_after = max(1, ceil(hits[0] + 60 - now)) if hits else 60
            return JSONResponse(
                {"detail": "Rate limit exceeded"},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )

        hits.append(now)
        return await call_next(request)

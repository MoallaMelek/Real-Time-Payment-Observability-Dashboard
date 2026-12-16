import time
from typing import Any


class MemoryCache:
    name = "memory"

    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, float | None]] = {}
        self._last_cleanup: float | None = None

    async def get(self, key: str) -> Any | None:
        item = self._store.get(key)
        if item is None:
            return None

        value, expires_at = item
        if expires_at is not None and expires_at <= time.monotonic():
            self._store.pop(key, None)
            return None
        return value

    async def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        now = time.monotonic()
        if self._last_cleanup is None or now - self._last_cleanup >= 60:
            for expired_key, (_, expiry) in list(self._store.items()):
                if expiry is not None and expiry <= now:
                    self._store.pop(expired_key)
            self._last_cleanup = now
        if ttl_seconds is not None and ttl_seconds <= 0:
            self._store.pop(key, None)
            return
        expires_at = now + ttl_seconds if ttl_seconds is not None else None
        self._store[key] = (value, expires_at)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def close(self) -> None:
        self._store.clear()
        self._last_cleanup = None

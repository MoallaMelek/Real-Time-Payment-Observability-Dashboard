import asyncio
import json
import unittest

from starlette.websockets import WebSocketState

from app.websocket.manager import WebSocketManager


class SlowWebSocket:
    client_state = WebSocketState.CONNECTED

    def __init__(self) -> None:
        self.sent: list[dict] = []
        self.release = asyncio.Event()

    async def accept(self) -> None:
        return None

    async def send_text(self, payload: str) -> None:
        await self.release.wait()
        self.sent.append(json.loads(payload))


class WebSocketManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_slow_client_gets_latest_snapshot_without_blocking_broadcast(self) -> None:
        manager = WebSocketManager()
        websocket = SlowWebSocket()
        await manager.connect(websocket)  # type: ignore[arg-type]

        await asyncio.wait_for(manager.broadcast({"state_version": 1}), timeout=0.05)
        await asyncio.wait_for(manager.broadcast({"state_version": 2}), timeout=0.05)
        metrics = await manager.metrics()
        self.assertEqual(metrics["messages_replaced"], 1)
        self.assertEqual(metrics["queue_depth"], 1)

        websocket.release.set()
        await asyncio.sleep(0.05)

        self.assertEqual([payload["state_version"] for payload in websocket.sent], [2])
        self.assertEqual((await manager.metrics())["messages_sent"], 1)
        await manager.disconnect(websocket)  # type: ignore[arg-type]

    async def test_stale_client_cleanup_cancels_idle_writer(self) -> None:
        manager = WebSocketManager()
        websocket = SlowWebSocket()
        await manager.connect(websocket)  # type: ignore[arg-type]
        writer = manager._clients[websocket].writer
        await asyncio.sleep(0)
        websocket.client_state = WebSocketState.DISCONNECTED

        await manager.broadcast({'state_version': 1})

        self.assertEqual(manager.count, 0)
        self.assertTrue(writer.done())
        self.assertTrue(writer.cancelled())
        self.assertEqual((await manager.metrics())['stale_connections'], 1)

    async def test_failed_writer_is_removed_without_waiting_for_next_broadcast(self) -> None:
        class BrokenSocket(SlowWebSocket):
            async def send_text(self, payload: str) -> None:
                raise RuntimeError("connection lost")

        manager = WebSocketManager()
        websocket = BrokenSocket()
        await manager.connect(websocket)
        writer = manager._clients[websocket].writer
        await manager.broadcast({"state_version": 1})
        await asyncio.wait_for(writer, timeout=0.5)
        self.assertEqual(manager.count, 0)
        self.assertEqual((await manager.metrics())["stale_connections"], 1)
        await manager.disconnect(websocket)
        self.assertEqual((await manager.metrics())["stale_connections"], 1)

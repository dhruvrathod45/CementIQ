"""WebSocket connection manager for sensors, alerts, and dashboard streams."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger("cementiq.ws")


class ConnectionManager:
    """Manages authenticated WebSocket clients grouped by stream channel."""

    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        self._channels[channel].add(websocket)
        logger.debug("WebSocket connected on channel=%s (total=%d)", channel, len(self._channels[channel]))

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        self._channels[channel].discard(websocket)
        logger.debug("WebSocket disconnected on channel=%s (total=%d)", channel, len(self._channels[channel]))

    async def broadcast(self, channel: str, payload: dict[str, Any]) -> None:
        clients = list(self._channels.get(channel, set()))
        if not clients:
            return
        stale: list[WebSocket] = []
        for ws in clients:
            try:
                await ws.send_json(payload)
            except Exception as exc:
                logger.warning(
                    "WebSocket send failed on channel=%s (%s).",
                    channel,
                    type(exc).__name__,
                )
                stale.append(ws)
        for ws in stale:
            self.disconnect(channel, ws)

    def active_counts(self) -> dict[str, int]:
        return {channel: len(conns) for channel, conns in self._channels.items()}


ws_manager = ConnectionManager()


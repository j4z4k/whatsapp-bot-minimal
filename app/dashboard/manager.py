import logging

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class DashboardManager:
    """Verwaltet WebSocket-Verbindungen zum Dashboard."""

    def __init__(self):
        self.connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.connections.append(ws)
        logger.info(f"Dashboard verbunden. Aktive Verbindungen: {len(self.connections)}")

    def disconnect(self, ws: WebSocket):
        self.connections.remove(ws)
        logger.info(f"Dashboard getrennt. Aktive Verbindungen: {len(self.connections)}")

    async def broadcast_order(self, order: dict):
        """Sendet eine neue Bestellung an alle verbundenen Dashboards."""
        disconnected = []
        for ws in self.connections:
            try:
                await ws.send_json(order)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.connections.remove(ws)


dashboard_manager = DashboardManager()

from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, symbol: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections[symbol].add(websocket)

    def disconnect(self, symbol: str, websocket: WebSocket) -> None:
        self.connections[symbol].discard(websocket)

    async def broadcast(self, symbol: str, message: dict) -> None:
        closed = []
        for ws in self.connections[symbol]:
            try:
                await ws.send_json(message)
            except Exception:
                closed.append(ws)
        for ws in closed:
            self.disconnect(symbol, ws)

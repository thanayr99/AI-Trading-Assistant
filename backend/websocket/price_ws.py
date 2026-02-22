import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from database import SessionLocal
from services.live_price_service import LivePriceService
from utils.market_hours import is_nse_market_open
from utils.security import decode_access_token
from utils.symbols import normalize_symbol
from websocket.manager import ConnectionManager

router = APIRouter()
manager = ConnectionManager()


@router.websocket("/ws/prices/{symbol}")
async def price_feed(websocket: WebSocket, symbol: str):
    symbol = normalize_symbol(symbol)
    await manager.connect(symbol, websocket)
    token = websocket.query_params.get("token")
    user_id = None
    if token:
        payload = decode_access_token(token)
        if payload and payload.get("sub"):
            try:
                user_id = int(payload["sub"])
            except Exception:
                user_id = None
    last_price = None
    try:
        while True:
            market_open = is_nse_market_open()
            price = last_price
            if market_open:
                db = SessionLocal()
                try:
                    if user_id:
                        price = await LivePriceService.get_ltp_upstox(db, user_id, symbol)
                finally:
                    db.close()
                if price is None:
                    price = LivePriceService.get_ltp_yahoo(symbol)
            else:
                # Keep chart stable outside market hours.
                price = price or LivePriceService.get_last_close_yahoo(symbol)

            if price is not None:
                last_price = float(price)
                await manager.broadcast(
                    symbol,
                    {"symbol": symbol, "price": round(float(price), 2), "market_open": market_open},
                )
            await asyncio.sleep(15)
    except WebSocketDisconnect:
        manager.disconnect(symbol, websocket)

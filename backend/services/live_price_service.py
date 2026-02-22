from __future__ import annotations

from sqlalchemy.orm import Session
import yfinance as yf

from services.upstox_service import UpstoxService
from utils.symbols import normalize_symbol


SYMBOL_TO_INSTRUMENT = {
    "RELIANCE": "NSE_EQ|INE002A01018",
    "TCS": "NSE_EQ|INE467B01029",
    "INFY": "NSE_EQ|INE009A01021",
    "HDFCBANK": "NSE_EQ|INE040A01034",
    "ICICIBANK": "NSE_EQ|INE090A01021",
    "SBIN": "NSE_EQ|INE062A01020",
    "LT": "NSE_EQ|INE018A01030",
    "ITC": "NSE_EQ|INE154A01025",
    "BHARTIARTL": "NSE_EQ|INE397D01024",
    "AXISBANK": "NSE_EQ|INE238A01034",
}


def _yahoo_symbol(symbol: str) -> str:
    s = normalize_symbol(symbol)
    if "." in s or s.startswith("^"):
        return s
    return f"{s}.NS"


class LivePriceService:
    @staticmethod
    async def get_ltp_upstox(db: Session, user_id: int, symbol: str) -> float | None:
        instrument = SYMBOL_TO_INSTRUMENT.get(normalize_symbol(symbol))
        if not instrument:
            return None
        try:
            resp = await UpstoxService.request(
                db,
                user_id,
                "GET",
                "/market-quote/ltp",
                params={"instrument_key": instrument},
            )
            data = resp.get("data") or {}
            row = data.get(instrument) or {}
            ltp = row.get("last_price")
            return float(ltp) if ltp is not None else None
        except Exception:
            return None

    @staticmethod
    def get_ltp_yahoo(symbol: str) -> float | None:
        try:
            ticker = yf.Ticker(_yahoo_symbol(symbol))
            info = ticker.fast_info
            ltp = info.get("lastPrice")
            if ltp:
                return float(ltp)
            hist = ticker.history(period="1d", interval="1m")
            if hist is not None and not hist.empty:
                return float(hist["Close"].iloc[-1])
        except Exception:
            return None
        return None

    @staticmethod
    def get_last_close_yahoo(symbol: str) -> float | None:
        try:
            ticker = yf.Ticker(_yahoo_symbol(symbol))
            hist = ticker.history(period="5d", interval="1d")
            if hist is not None and not hist.empty:
                return float(hist["Close"].iloc[-1])
        except Exception:
            return None
        return None

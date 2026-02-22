from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
MARKET_OPEN = time(9, 0)
MARKET_CLOSE = time(15, 30)


def _now_ist() -> datetime:
    return datetime.now(IST)


def is_nse_market_open(now_ist: datetime | None = None) -> bool:
    now = now_ist or _now_ist()
    if now.weekday() >= 5:  # Saturday/Sunday
        return False
    current = now.time()
    return MARKET_OPEN <= current <= MARKET_CLOSE


def next_nse_open(now_ist: datetime | None = None) -> datetime:
    now = now_ist or _now_ist()
    candidate = now.replace(hour=MARKET_OPEN.hour, minute=MARKET_OPEN.minute, second=0, microsecond=0)
    if now.weekday() < 5 and now.time() < MARKET_OPEN:
        return candidate
    candidate = candidate + timedelta(days=1)
    while candidate.weekday() >= 5:
        candidate = candidate + timedelta(days=1)
    return candidate


def market_session_status(now_ist: datetime | None = None) -> dict:
    now = now_ist or _now_ist()
    open_now = is_nse_market_open(now)
    return {
        "market_open": open_now,
        "timezone": "Asia/Kolkata",
        "now": now.isoformat(),
        "opens_at": (now if open_now else next_nse_open(now)).isoformat(),
        "closes_at": now.replace(hour=MARKET_CLOSE.hour, minute=MARKET_CLOSE.minute, second=0, microsecond=0).isoformat(),
    }


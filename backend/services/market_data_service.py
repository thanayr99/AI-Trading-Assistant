from datetime import datetime, timedelta
import random

import yfinance as yf
from sqlalchemy.orm import Session

from models.historical_data import HistoricalData
from utils.symbols import normalize_symbol


class MarketDataService:
    default_universe = [
        "RELIANCE",
        "TCS",
        "INFY",
        "HDFCBANK",
        "ICICIBANK",
        "SBIN",
        "BHARTIARTL",
        "LT",
        "ITC",
        "HINDUNILVR",
    ]

    @classmethod
    def get_universe(cls) -> list[str]:
        return cls.default_universe

    @staticmethod
    def _yahoo_symbol(symbol: str) -> str:
        sym = normalize_symbol(symbol)
        if "." in sym or sym.startswith("^"):
            return sym
        # Default to NSE for plain Indian symbols used in this app.
        return f"{sym}.NS"

    @classmethod
    def get_intraday_series(cls, symbol: str, period: str = "1d", interval: str = "5m") -> list[dict]:
        y_symbol = cls._yahoo_symbol(symbol)
        try:
            hist = yf.Ticker(y_symbol).history(period=period, interval=interval)
            if hist is None or hist.empty:
                return []
            rows = []
            for ts, row in hist.tail(120).iterrows():
                rows.append(
                    {
                        "t": ts.strftime("%I:%M %p"),
                        "price": round(float(row["Close"]), 2),
                    }
                )
            return rows
        except Exception:
            return []

    @classmethod
    def get_market_snapshot(cls, symbols: list[str] | None = None) -> list[dict]:
        tickers = symbols or cls.default_universe
        result: list[dict] = []
        for symbol in tickers:
            yf_symbol = cls._yahoo_symbol(symbol)
            try:
                info = yf.Ticker(yf_symbol).fast_info
                last_price = float(info.get("lastPrice") or 0)
                prev_close = float(info.get("previousClose") or 0)
                day_high = float(info.get("dayHigh") or 0)
                day_low = float(info.get("dayLow") or 0)
                volume = float(info.get("lastVolume") or 0)
                change = last_price - prev_close if prev_close else 0
                change_pct = ((change / prev_close) * 100) if prev_close else 0
                result.append(
                    {
                        "symbol": symbol,
                        "price": round(last_price, 2),
                        "change": round(change, 2),
                        "change_pct": round(change_pct, 2),
                        "day_high": round(day_high, 2),
                        "day_low": round(day_low, 2),
                        "volume": int(volume),
                    }
                )
            except Exception:
                result.append(
                    {
                        "symbol": symbol,
                        "price": 0,
                        "change": 0,
                        "change_pct": 0,
                        "day_high": 0,
                        "day_low": 0,
                        "volume": 0,
                    }
                )
        return result

    @staticmethod
    def load_from_yahoo(db: Session, symbol: str, period: str = "3mo", interval: str = "5m") -> int:
        y_symbol = MarketDataService._yahoo_symbol(symbol)
        ticker = yf.Ticker(y_symbol)

        # Use valid Yahoo ranges for intraday intervals, then fallback to daily history.
        attempts = [(period, interval), ("60d", "5m"), ("1y", "1d"), ("5d", "1d")]
        data = None
        for p, i in attempts:
            try:
                candidate = ticker.history(period=p, interval=i)
            except Exception:
                continue
            if candidate is not None and not candidate.empty:
                data = candidate
                break
        if data is None or data.empty:
            return 0

        inserted = 0
        for ts, row in data.iterrows():
            exists = (
                db.query(HistoricalData)
                .filter(HistoricalData.symbol == symbol, HistoricalData.timestamp == ts.to_pydatetime())
                .first()
            )
            if exists:
                continue
            db.add(
                HistoricalData(
                    symbol=symbol,
                    timestamp=ts.to_pydatetime(),
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row["Volume"]),
                )
            )
            inserted += 1
        db.commit()
        return inserted

    @staticmethod
    def fetch_and_store_candles(db: Session, symbol: str = "RELIANCE") -> int:
        now = datetime.utcnow().replace(second=0, microsecond=0)
        base = random.uniform(2400, 2600)
        close = base + random.uniform(-20, 20)
        entry = HistoricalData(
            symbol=symbol,
            timestamp=now,
            open=base,
            high=max(base, close) + random.uniform(1, 10),
            low=min(base, close) - random.uniform(1, 10),
            close=close,
            volume=random.uniform(100000, 800000),
        )
        db.add(entry)
        db.commit()
        return 1

    @staticmethod
    def seed_data(db: Session, symbol: str = "RELIANCE", days: int = 30) -> int:
        now = datetime.utcnow().replace(second=0, microsecond=0) - timedelta(days=days)
        created = 0
        price = random.uniform(2200, 2400)
        for i in range(days * 288):
            ts = now + timedelta(minutes=i * 5)
            move = random.uniform(-8, 8)
            close = max(100, price + move)
            db.add(HistoricalData(
                symbol=symbol,
                timestamp=ts,
                open=price,
                high=max(price, close) + random.uniform(0.2, 4),
                low=min(price, close) - random.uniform(0.2, 4),
                close=close,
                volume=random.uniform(12000, 220000),
            ))
            price = close
            created += 1
        db.commit()
        return created

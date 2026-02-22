"""Feature engineering for training and live inference."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import ta

FEATURE_COLUMNS: List[str] = [
    "open",
    "high",
    "low",
    "close",
    "volume",
    "rsi",
    "ema20",
    "ema50",
    "macd",
    "atr",
]


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add RSI/EMA/MACD/ATR indicators and return cleaned frame."""
    out = df.copy()
    out["rsi"] = ta.momentum.RSIIndicator(close=out["close"], window=14).rsi()
    out["ema20"] = ta.trend.EMAIndicator(close=out["close"], window=20).ema_indicator()
    out["ema50"] = ta.trend.EMAIndicator(close=out["close"], window=50).ema_indicator()
    out["macd"] = ta.trend.MACD(close=out["close"]).macd()
    out["atr"] = ta.volatility.AverageTrueRange(
        high=out["high"],
        low=out["low"],
        close=out["close"],
        window=14,
    ).average_true_range()
    return out.dropna().reset_index(drop=True)


def build_supervised_sequences(
    df: pd.DataFrame,
    news_vectors: np.ndarray,
    stock_ids: np.ndarray,
    lookback: int = 30,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Build dataset:
    X_price: [N, lookback, 10]
    X_news: [N, news_dim]
    X_stock: [N]
    y: [N]
    """
    if len(df) != len(news_vectors) or len(df) != len(stock_ids):
        raise ValueError("Dataframe/news_vectors/stock_ids must have same length")

    prices = df[FEATURE_COLUMNS].values.astype(np.float32)
    closes = df["close"].values.astype(np.float32)

    x_price: List[np.ndarray] = []
    x_news: List[np.ndarray] = []
    x_stock: List[int] = []
    y: List[float] = []

    for i in range(lookback, len(df) - 1):
        seq = prices[i - lookback : i]
        label = 1.0 if closes[i + 1] > closes[i] else 0.0

        x_price.append(seq)
        x_news.append(news_vectors[i])
        x_stock.append(int(stock_ids[i]))
        y.append(label)

    return (
        np.asarray(x_price, dtype=np.float32),
        np.asarray(x_news, dtype=np.float32),
        np.asarray(x_stock, dtype=np.int64),
        np.asarray(y, dtype=np.float32),
    )


@dataclass
class LiveFeatureMemory:
    """Rolling per-symbol memory to generate model-ready sequences."""

    lookback: int = 30
    candles: Dict[str, Deque[dict]] = field(default_factory=dict)

    def _store(self, symbol: str) -> Deque[dict]:
        if symbol not in self.candles:
            self.candles[symbol] = deque(maxlen=max(200, self.lookback + 50))
        return self.candles[symbol]

    def add_candle(self, symbol: str, candle: dict) -> None:
        """Store one normalized candle."""
        required = {"open", "high", "low", "close", "volume"}
        if not required.issubset(candle.keys()):
            return
        self._store(symbol).append(
            {
                "open": float(candle["open"]),
                "high": float(candle["high"]),
                "low": float(candle["low"]),
                "close": float(candle["close"]),
                "volume": float(candle["volume"]),
            }
        )

    def _frame(self, symbol: str) -> Optional[pd.DataFrame]:
        store = self._store(symbol)
        if len(store) < max(self.lookback + 5, 60):
            return None
        return pd.DataFrame(list(store))

    def latest_sequence(self, symbol: str) -> Optional[np.ndarray]:
        """Return latest [lookback, 10] feature matrix if enough data exists."""
        frame = self._frame(symbol)
        if frame is None:
            return None
        feat = add_indicators(frame)
        if len(feat) < self.lookback:
            return None
        seq = feat[FEATURE_COLUMNS].tail(self.lookback).values.astype(np.float32)
        return seq

    def latest_atr(self, symbol: str) -> Optional[float]:
        """Return latest ATR for stop-loss sizing."""
        frame = self._frame(symbol)
        if frame is None:
            return None
        feat = add_indicators(frame)
        if feat.empty:
            return None
        return float(feat.iloc[-1]["atr"])


"""Train multi-stock transformer model with news features."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import os
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import requests
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score
from sklearn.model_selection import TimeSeriesSplit
from torch.utils.data import DataLoader, Dataset, Subset

from ai_quant_system.config import settings
from ai_quant_system.data.feature_engine import add_indicators, build_supervised_sequences
from ai_quant_system.model.transformer_model import StockPriceTransformer, TransformerConfig
from ai_quant_system.news.news_engine import NewsEngine
from ai_quant_system.utils.logger import get_logger

try:
    import yfinance as yf
except Exception:  # pragma: no cover - optional fallback package
    yf = None


log = get_logger("train_transformer")


class MultiStockDataset(Dataset):
    """Torch dataset for multi-input model."""

    def __init__(self, x_price: np.ndarray, x_news: np.ndarray, x_stock: np.ndarray, y: np.ndarray) -> None:
        self.x_price = torch.tensor(x_price, dtype=torch.float32)
        self.x_news = torch.tensor(x_news, dtype=torch.float32)
        self.x_stock = torch.tensor(x_stock, dtype=torch.long)
        self.y = torch.tensor(y, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.y)

    def __getitem__(self, idx: int):
        return self.x_price[idx], self.x_news[idx], self.x_stock[idx], self.y[idx]


def _headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {settings.upstox_access_token}",
        "Accept": "application/json",
    }


def fetch_upstox_history(symbol: str, days: int = 180, interval: str = "30minute") -> pd.DataFrame:
    """
    Fetch historical candles via Upstox.
    Requires SYMBOL_TO_INSTRUMENT_JSON mapping in env.
    """
    token = settings.symbol_to_instrument.get(symbol, "")
    if not token or not settings.upstox_access_token:
        return pd.DataFrame()

    to_date = datetime.now(timezone.utc).date().isoformat()
    from_date = (datetime.now(timezone.utc).date() - timedelta(days=days)).isoformat()
    url = f"{settings.upstox_base_url}/historical-candle/{token}/{interval}/{to_date}/{from_date}"
    try:
        resp = requests.get(url, headers=_headers(), timeout=20)
        resp.raise_for_status()
        data = resp.json().get("data", {}).get("candles", [])
        if not data:
            return pd.DataFrame()
        frame = pd.DataFrame(data, columns=["timestamp", "open", "high", "low", "close", "volume", "oi"])
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
        frame = frame.sort_values("timestamp").reset_index(drop=True)
        return frame[["timestamp", "open", "high", "low", "close", "volume"]]
    except Exception as exc:
        log.warning("Upstox history failed for %s: %s", symbol, exc)
        return pd.DataFrame()


def _fetch_yf(symbol: str, period: str, interval: str) -> pd.DataFrame:
    """Internal helper for yfinance history fetch."""
    if yf is None:
        return pd.DataFrame()
    try:
        candidates = [f"{symbol}.NS", symbol]
        df = pd.DataFrame()
        for ticker_symbol in candidates:
            ticker = yf.Ticker(ticker_symbol)
            df = ticker.history(period=period, interval=interval).reset_index()
            if not df.empty:
                break
        if df.empty:
            return pd.DataFrame()
        out = df.rename(
            columns={
                "Datetime": "timestamp",
                "Date": "timestamp",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            }
        )
        out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True)
        return out[["timestamp", "open", "high", "low", "close", "volume"]].dropna()
    except Exception as exc:
        log.warning("Yahoo history failed for %s period=%s interval=%s: %s", symbol, period, interval, exc)
        return pd.DataFrame()


def fetch_yfinance_history(symbol: str) -> pd.DataFrame:
    """
    Fallback historical fetch from Yahoo Finance.
    - Intraday data in Yahoo is limited to recent windows.
    - We first try recent intraday, then long daily history.
    """
    df = _fetch_yf(symbol, period="60d", interval="15m")
    if not df.empty:
        return df
    df = _fetch_yf(symbol, period="1y", interval="1d")
    if not df.empty:
        return df
    return _fetch_yf(symbol, period="5d", interval="1d")


def synthetic_history(symbol: str, periods: int = 500) -> pd.DataFrame:
    """Generate synthetic OHLCV when providers are unavailable."""
    rng = np.random.default_rng(abs(hash(symbol)) % (2**32))
    base = float(rng.uniform(500, 3000))
    ts = pd.date_range(end=pd.Timestamp.utcnow(), periods=periods, freq="15min")
    moves = rng.normal(0, 0.004, size=periods)
    close = base * np.cumprod(1 + moves)
    open_ = np.roll(close, 1)
    open_[0] = close[0]
    high = np.maximum(open_, close) * (1 + rng.uniform(0.0003, 0.005, size=periods))
    low = np.minimum(open_, close) * (1 - rng.uniform(0.0003, 0.005, size=periods))
    volume = rng.integers(10000, 500000, size=periods)
    return pd.DataFrame(
        {
            "timestamp": ts,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )


def fetch_history(symbol: str) -> pd.DataFrame:
    """Try Upstox first then yfinance fallback."""
    use_upstox = os.getenv("TRAIN_USE_UPSTOX_HISTORY", "false").lower() in {"1", "true", "yes", "on"}
    df = fetch_upstox_history(symbol) if use_upstox else pd.DataFrame()
    if df.empty:
        df = fetch_yfinance_history(symbol)
    if df.empty:
        log.warning("Falling back to synthetic history for %s", symbol)
        df = synthetic_history(symbol)
    return df


def build_news_series(news_engine: NewsEngine, symbol: str, sector: str, timestamps: pd.Series) -> np.ndarray:
    """
    Build per-row news vectors aligned to each timestamp.
    Uses daily cache so the model only sees information available by date.
    """
    cache: Dict[str, np.ndarray] = {}
    vectors: List[np.ndarray] = []
    for ts in timestamps:
        day_key = pd.Timestamp(ts).date().isoformat()
        if day_key not in cache:
            cache[day_key] = news_engine.build_news_vector(symbol, sector)
        vectors.append(cache[day_key])
    return np.asarray(vectors, dtype=np.float32)


def build_multistock_dataset(symbols: List[str]) -> Tuple[MultiStockDataset, Dict[str, int]]:
    """Assemble supervised dataset across symbols."""
    news_engine = NewsEngine()
    stock_to_id = {sym: idx for idx, sym in enumerate(symbols)}

    all_x_price: List[np.ndarray] = []
    all_x_news: List[np.ndarray] = []
    all_x_stock: List[np.ndarray] = []
    all_y: List[np.ndarray] = []

    for sym in symbols:
        raw = fetch_history(sym)
        if raw.empty or len(raw) < 100:
            log.warning("Skipping %s due to insufficient historical data", sym)
            continue

        feat = add_indicators(raw[["open", "high", "low", "close", "volume"]])
        if len(feat) < 100:
            log.warning("Skipping %s due to insufficient feature rows", sym)
            continue

        sector = settings.symbol_to_sector.get(sym, "Market")
        news_vec = build_news_series(news_engine, sym, sector, raw["timestamp"].tail(len(feat)).reset_index(drop=True))
        stock_ids = np.full(len(feat), stock_to_id[sym], dtype=np.int64)

        x_price, x_news, x_stock, y = build_supervised_sequences(
            feat,
            news_vec,
            stock_ids,
            lookback=settings.lookback_steps,
        )
        if len(y) == 0:
            continue
        all_x_price.append(x_price)
        all_x_news.append(x_news)
        all_x_stock.append(x_stock)
        all_y.append(y)
        log.info("Prepared %s samples=%d", sym, len(y))

    if not all_y:
        raise RuntimeError("No training samples created. Check data/news configuration.")

    dataset = MultiStockDataset(
        np.concatenate(all_x_price, axis=0),
        np.concatenate(all_x_news, axis=0),
        np.concatenate(all_x_stock, axis=0),
        np.concatenate(all_y, axis=0),
    )
    return dataset, stock_to_id


@dataclass
class FoldMetrics:
    loss: float
    accuracy: float


def train_one_fold(
    model: StockPriceTransformer,
    train_loader: DataLoader,
    val_loader: DataLoader,
    device: str,
) -> FoldMetrics:
    criterion = nn.BCELoss()
    optim = torch.optim.Adam(model.parameters(), lr=settings.learning_rate)

    for epoch in range(settings.train_epochs):
        model.train()
        losses: List[float] = []
        for x_price, x_news, x_stock, y in train_loader:
            x_price = x_price.to(device)
            x_news = x_news.to(device)
            x_stock = x_stock.to(device)
            y = y.to(device)

            optim.zero_grad(set_to_none=True)
            probs = model(x_price, x_news, x_stock)
            loss = criterion(probs, y)
            loss.backward()
            optim.step()
            losses.append(float(loss.item()))
        log.info("Epoch %d train_loss=%.5f", epoch + 1, float(np.mean(losses)))

    model.eval()
    y_true: List[int] = []
    y_pred: List[int] = []
    val_losses: List[float] = []
    with torch.no_grad():
        for x_price, x_news, x_stock, y in val_loader:
            x_price = x_price.to(device)
            x_news = x_news.to(device)
            x_stock = x_stock.to(device)
            y = y.to(device)
            probs = model(x_price, x_news, x_stock)
            loss = criterion(probs, y)
            val_losses.append(float(loss.item()))
            y_true.extend(y.int().cpu().tolist())
            y_pred.extend((probs >= 0.5).int().cpu().tolist())
    acc = float(accuracy_score(y_true, y_pred))
    return FoldMetrics(loss=float(np.mean(val_losses)), accuracy=acc)


def run_training() -> None:
    """Entry point for model training with walk-forward validation."""
    symbols = settings.symbols
    dataset, stock_to_id = build_multistock_dataset(symbols)
    log.info("Final dataset size: %d", len(dataset))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = TransformerConfig(
        price_feature_dim=settings.price_feature_dim,
        news_feature_dim=settings.news_feature_dim,
        hidden_dim=settings.transformer_hidden_dim,
        num_heads=settings.transformer_heads,
        num_layers=settings.transformer_layers,
        dropout=settings.dropout,
        num_stocks=max(64, len(stock_to_id) + 1),
        stock_embedding_dim=settings.stock_embedding_dim,
    )
    model = StockPriceTransformer(cfg).to(device)

    splitter = TimeSeriesSplit(n_splits=4)
    best_acc = -1.0
    best_state = None

    for fold, (train_idx, val_idx) in enumerate(splitter.split(np.arange(len(dataset))), start=1):
        train_loader = DataLoader(
            Subset(dataset, train_idx.tolist()),
            batch_size=settings.train_batch_size,
            shuffle=False,  # no leakage from temporal shuffling
        )
        val_loader = DataLoader(
            Subset(dataset, val_idx.tolist()),
            batch_size=settings.train_batch_size,
            shuffle=False,
        )
        fold_model = StockPriceTransformer(cfg).to(device)
        metrics = train_one_fold(fold_model, train_loader, val_loader, device)
        log.info("Fold %d val_loss=%.5f val_acc=%.4f", fold, metrics.loss, metrics.accuracy)
        if metrics.accuracy > best_acc:
            best_acc = metrics.accuracy
            best_state = fold_model.state_dict()

    if best_state is None:
        raise RuntimeError("Training failed to produce a model state")

    model.load_state_dict(best_state)
    save_payload = {
        "state_dict": model.state_dict(),
        "stock_to_id": stock_to_id,
        "config": cfg.__dict__,
        "saved_at": datetime.utcnow().isoformat(),
    }
    torch.save(save_payload, settings.model_path)
    log.info("Model saved to %s | best_val_acc=%.4f", settings.model_path, best_acc)


if __name__ == "__main__":
    run_training()

"""Central configuration for the AI quant trading system."""

from __future__ import annotations

import json
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List


def _load_env_file(path: Path) -> None:
    """Load KEY=VALUE pairs into process environment if file exists."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _env(*names: str, default: str = "") -> str:
    """Return first non-empty environment variable from provided names."""
    for name in names:
        val = os.getenv(name)
        if val:
            return val
    return default


_ROOT = Path(__file__).resolve().parents[1]
_load_env_file(_ROOT / "backend" / ".env")
_load_env_file(_ROOT / "ai_quant_system" / ".env")


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    """Runtime settings loaded from environment variables."""

    upstox_access_token: str = _env("UPSTOX_ACCESS_TOKEN", "UPSTOX_TOKEN", "ACCESS_TOKEN", default="")
    upstox_ws_url: str = os.getenv("UPSTOX_WS_URL", "wss://api.upstox.com/v3/feed/market-data-feed")
    upstox_base_url: str = os.getenv("UPSTOX_BASE_URL", "https://api.upstox.com/v2")
    upstox_order_base_url: str = os.getenv("UPSTOX_ORDER_BASE_URL", "https://api-hft.upstox.com/v2")

    paper_trading: bool = _bool("PAPER_TRADING", True)
    initial_capital: float = _float("INITIAL_CAPITAL", 1_000_000.0)
    risk_per_trade: float = _float("RISK_PER_TRADE", 0.01)
    max_daily_drawdown: float = _float("MAX_DAILY_DRAWDOWN", 0.03)
    atr_stop_multiplier: float = _float("ATR_STOP_MULTIPLIER", 1.8)

    lookback_steps: int = _int("LOOKBACK_STEPS", 30)
    price_feature_dim: int = _int("PRICE_FEATURE_DIM", 10)
    news_feature_dim: int = _int("NEWS_FEATURE_DIM", 8)
    stock_embedding_dim: int = _int("STOCK_EMBEDDING_DIM", 16)
    transformer_hidden_dim: int = _int("TRANSFORMER_HIDDEN_DIM", 64)
    transformer_heads: int = _int("TRANSFORMER_HEADS", 4)
    transformer_layers: int = _int("TRANSFORMER_LAYERS", 2)
    dropout: float = _float("TRANSFORMER_DROPOUT", 0.1)

    train_epochs: int = _int("TRAIN_EPOCHS", 8)
    train_batch_size: int = _int("TRAIN_BATCH_SIZE", 64)
    learning_rate: float = _float("TRAIN_LR", 1e-3)

    model_path: str = os.getenv("MODEL_PATH", "ai_quant_system/transformer_model.pth")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    symbols: List[str] = field(
        default_factory=lambda: json.loads(
            os.getenv(
                "SYMBOLS_JSON",
                '["RELIANCE","TCS","INFY","HDFCBANK","ICICIBANK","SBIN","LT","ITC","BHARTIARTL","AXISBANK"]',
            )
        )
    )
    symbol_to_instrument: Dict[str, str] = field(
        default_factory=lambda: json.loads(os.getenv("SYMBOL_TO_INSTRUMENT_JSON", "{}"))
    )
    symbol_to_sector: Dict[str, str] = field(
        default_factory=lambda: json.loads(
            os.getenv(
                "SYMBOL_TO_SECTOR_JSON",
                '{"RELIANCE":"Energy","TCS":"IT","INFY":"IT","HDFCBANK":"Banking","ICICIBANK":"Banking"}',
            )
        )
    )

    news_api_url: str = os.getenv("NEWS_API_URL", "https://newsapi.org/v2/everything")
    news_api_key: str = os.getenv("NEWS_API_KEY", "")

    buy_threshold: float = _float("BUY_THRESHOLD", 0.75)
    sell_threshold: float = _float("SELL_THRESHOLD", 0.25)


settings = Settings()

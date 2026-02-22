"""Runtime entrypoint for live AI trading engine."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict

import torch

from ai_quant_system.config import settings
from ai_quant_system.model.transformer_model import StockPriceTransformer, TransformerConfig
from ai_quant_system.news.news_engine import NewsEngine
from ai_quant_system.trading.order_engine import OrderEngine
from ai_quant_system.trading.risk_manager import RiskManager
from ai_quant_system.trading.upstox_ws import UpstoxLiveEngine
from ai_quant_system.utils.logger import get_logger


log = get_logger("ai_quant_main")


def _build_model(stock_count: int) -> StockPriceTransformer:
    cfg = TransformerConfig(
        price_feature_dim=settings.price_feature_dim,
        news_feature_dim=settings.news_feature_dim,
        hidden_dim=settings.transformer_hidden_dim,
        num_heads=settings.transformer_heads,
        num_layers=settings.transformer_layers,
        dropout=settings.dropout,
        num_stocks=max(64, stock_count + 1),
        stock_embedding_dim=settings.stock_embedding_dim,
    )
    return StockPriceTransformer(cfg)


def _load_checkpoint() -> tuple[StockPriceTransformer, Dict[str, int]]:
    path = Path(settings.model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Model file not found at '{path}'. Run training first: "
            "python -m ai_quant_system.training.train_transformer"
        )
    payload = torch.load(path, map_location="cpu")
    stock_to_id = payload.get("stock_to_id") or {sym: i for i, sym in enumerate(settings.symbols)}
    model = _build_model(len(stock_to_id))
    model.load_state_dict(payload["state_dict"])
    model.eval()
    return model, stock_to_id


def run() -> None:
    """Load model and start websocket-driven trading loop."""
    model, stock_to_id = _load_checkpoint()
    news_engine = NewsEngine()
    risk_manager = RiskManager()
    order_engine = OrderEngine(paper_mode=settings.paper_trading)

    if not settings.symbol_to_instrument:
        log.warning(
            "SYMBOL_TO_INSTRUMENT_JSON is empty. Live subscriptions/orders need instrument token mapping."
        )

    engine = UpstoxLiveEngine(
        model=model,
        symbol_to_id=stock_to_id,
        symbol_to_instrument=settings.symbol_to_instrument,
        news_engine=news_engine,
        risk_manager=risk_manager,
        order_engine=order_engine,
    )
    log.info("Starting live engine | paper_mode=%s symbols=%s", settings.paper_trading, settings.symbols)
    engine.run_in_background()

    try:
        while True:
            time.sleep(3)
    except KeyboardInterrupt:
        log.info("Shutting down live engine.")


if __name__ == "__main__":
    run()


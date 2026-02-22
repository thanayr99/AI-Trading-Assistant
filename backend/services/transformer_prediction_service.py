from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from models.historical_data import HistoricalData
from services.market_data_service import MarketDataService
from utils.risk import confidence_from_probability, risk_from_probability

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_quant_system.data.feature_engine import FEATURE_COLUMNS, add_indicators
from ai_quant_system.model.transformer_model import StockPriceTransformer, TransformerConfig
from ai_quant_system.news.news_engine import NewsEngine


class TransformerPredictionService:
    _model: StockPriceTransformer | None = None
    _stock_to_id: dict[str, int] = {}
    _news_engine: NewsEngine | None = None
    _device: str = "cuda" if torch.cuda.is_available() else "cpu"
    _model_path = ROOT_DIR / "ai_quant_system" / "transformer_model.pth"

    @classmethod
    def _load_model(cls) -> None:
        if cls._model is not None:
            return
        if not cls._model_path.exists():
            raise ValueError("Transformer model not found. Run: python -m ai_quant_system.training.train_transformer")

        payload = torch.load(str(cls._model_path), map_location=cls._device)
        cfg_raw = payload.get("config") or {}
        cfg = TransformerConfig(
            price_feature_dim=int(cfg_raw.get("price_feature_dim", 10)),
            news_feature_dim=int(cfg_raw.get("news_feature_dim", 8)),
            hidden_dim=int(cfg_raw.get("hidden_dim", 64)),
            num_heads=int(cfg_raw.get("num_heads", 4)),
            num_layers=int(cfg_raw.get("num_layers", 2)),
            dropout=float(cfg_raw.get("dropout", 0.1)),
            num_stocks=int(cfg_raw.get("num_stocks", 128)),
            stock_embedding_dim=int(cfg_raw.get("stock_embedding_dim", 16)),
        )
        model = StockPriceTransformer(cfg).to(cls._device)
        model.load_state_dict(payload["state_dict"])
        model.eval()
        cls._model = model
        cls._stock_to_id = payload.get("stock_to_id") or {}
        cls._news_engine = NewsEngine()

    @staticmethod
    def _rows_for_symbol(db, symbol: str):
        return db.query(HistoricalData).filter(HistoricalData.symbol == symbol).order_by(HistoricalData.timestamp).all()

    @classmethod
    def _ensure_rows(cls, db, symbol: str):
        rows = cls._rows_for_symbol(db, symbol)
        if len(rows) < 120:
            inserted = MarketDataService.load_from_yahoo(db, symbol, period="60d", interval="5m")
            if inserted == 0:
                MarketDataService.seed_data(db, symbol, days=10)
            rows = cls._rows_for_symbol(db, symbol)
        return rows

    @classmethod
    def predict(cls, db, symbol: str, requested_time: datetime | None = None) -> dict:
        cls._load_model()
        assert cls._model is not None
        assert cls._news_engine is not None

        rows = cls._ensure_rows(db, symbol)
        if len(rows) < 60:
            raise ValueError(f"Not enough data for transformer prediction: found {len(rows)} rows.")

        df = pd.DataFrame(
            [{"open": r.open, "high": r.high, "low": r.low, "close": r.close, "volume": r.volume} for r in rows]
        )
        feat = add_indicators(df)
        if len(feat) < 30:
            raise ValueError("Not enough indicator rows for transformer prediction.")

        seq = feat[FEATURE_COLUMNS].tail(30).replace([np.inf, -np.inf], np.nan).dropna()
        if len(seq) < 30:
            raise ValueError("Non-finite sequence values after preprocessing.")
        seq_np = seq.to_numpy(dtype=np.float32)

        sector_map = {
            "RELIANCE": "Energy",
            "TCS": "IT",
            "INFY": "IT",
            "HDFCBANK": "Banking",
            "ICICIBANK": "Banking",
            "SBIN": "Banking",
        }
        news_vec = cls._news_engine.build_news_vector(symbol, sector_map.get(symbol, "Market"))
        stock_id = int(cls._stock_to_id.get(symbol, 0))

        price_t = torch.tensor(seq_np, dtype=torch.float32, device=cls._device).unsqueeze(0)
        news_t = torch.tensor(news_vec, dtype=torch.float32, device=cls._device).unsqueeze(0)
        stock_t = torch.tensor([stock_id], dtype=torch.long, device=cls._device)

        with torch.no_grad():
            probability_up = float(cls._model.predict_proba(price_t, news_t, stock_t).item())

        direction = "UP" if probability_up >= 0.5 else "DOWN"
        confidence = confidence_from_probability(probability_up if direction == "UP" else 1 - probability_up)
        risk = risk_from_probability(probability_up)

        current_price = float(feat.iloc[-1]["close"])
        returns = feat["close"].pct_change().dropna().tail(30)
        vol = float(returns.std()) if not returns.empty else 0.01
        edge = (probability_up - 0.5) * 2.0
        expected_change_pct = float(np.clip(edge * vol * 100, -5.0, 5.0))
        predicted_price = current_price * (1 + expected_change_pct / 100)
        expected_change_amount = predicted_price - current_price

        return {
            "symbol": symbol,
            "prediction": direction,
            "probability": round(probability_up, 4),
            "confidence": confidence,
            "risk_level": risk,
            "current_price": round(current_price, 2),
            "predicted_price": round(float(predicted_price), 2),
            "expected_change_amount": round(float(expected_change_amount), 2),
            "expected_change_pct": round(float(expected_change_pct), 2),
            "requested_time": requested_time.isoformat() if requested_time else None,
            "predicted_for": (
                requested_time.isoformat() if requested_time else (datetime.utcnow() + timedelta(minutes=5)).isoformat()
            ),
            "next_update_eta": (datetime.utcnow() + timedelta(minutes=5)).isoformat(),
            "model_source": "transformer",
        }


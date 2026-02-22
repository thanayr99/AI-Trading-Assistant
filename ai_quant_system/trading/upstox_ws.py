"""Live trading loop using Upstox websocket ticks/candles."""

from __future__ import annotations

import json
import threading
from typing import Dict, Optional

import numpy as np
import requests
import torch
from websocket import WebSocketApp

from ai_quant_system.config import settings
from ai_quant_system.data.feature_engine import LiveFeatureMemory
from ai_quant_system.model.transformer_model import StockPriceTransformer
from ai_quant_system.news.news_engine import NewsEngine
from ai_quant_system.trading.order_engine import OrderEngine, OrderRequest
from ai_quant_system.trading.risk_manager import RiskManager
from ai_quant_system.utils.logger import get_logger


class UpstoxLiveEngine:
    """Consumes market feed, predicts, applies risk, and executes orders."""

    def __init__(
        self,
        model: StockPriceTransformer,
        symbol_to_id: Dict[str, int],
        symbol_to_instrument: Dict[str, str],
        news_engine: NewsEngine,
        risk_manager: RiskManager,
        order_engine: OrderEngine,
        device: str = "cpu",
    ) -> None:
        self.log = get_logger(self.__class__.__name__)
        self.model = model.to(device)
        self.model.eval()
        self.device = device
        self.news_engine = news_engine
        self.risk_manager = risk_manager
        self.order_engine = order_engine
        self.feature_memory = LiveFeatureMemory(lookback=settings.lookback_steps)
        self.symbol_to_id = symbol_to_id
        self.symbol_to_instrument = symbol_to_instrument
        self._ws: Optional[WebSocketApp] = None
        self._warned_binary_payload = False

    def _headers(self) -> list[str]:
        return [f"Authorization: Bearer {settings.upstox_access_token}"]

    def _authorized_ws_url(self) -> str:
        """
        Resolve authorized websocket URL from Upstox REST authorize endpoint.
        Upstox commonly requires this pre-step before socket handshake.
        """
        if not settings.upstox_access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN is required for websocket authorization")

        base = settings.upstox_base_url.rstrip("/")
        root = base[:-3] if base.endswith("/v2") else base
        candidates = [
            f"{root}/v3/feed/market-data-feed/authorize",
            f"{base}/feed/market-data-feed/authorize",
            f"{root}/v2/feed/market-data-feed/authorize",
        ]
        headers = {
            "Authorization": f"Bearer {settings.upstox_access_token}",
            "Accept": "application/json",
            "Api-Version": "2.0",
        }
        errors = []
        for url in candidates:
            try:
                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                payload = response.json()
                data = payload.get("data") or {}
                redirect = data.get("authorized_redirect_uri") or data.get("authorizedRedirectUri")
                if redirect:
                    return str(redirect)
                errors.append(f"{url} missing redirect field")
            except Exception as exc:
                errors.append(f"{url} -> {exc}")
        raise ValueError("All WS authorize endpoints failed: " + " | ".join(errors))

    def _on_open(self, ws: WebSocketApp) -> None:
        self.log.info("Upstox websocket opened")
        keys = [
            self.symbol_to_instrument.get(sym)
            for sym in settings.symbols
            if self.symbol_to_instrument.get(sym)
        ]
        payload = {
            "guid": "ai-quant-guid",
            "method": "sub",
            "data": {"mode": "full", "instrumentKeys": keys},
        }
        ws.send(json.dumps(payload))
        self.log.info("Subscribed to %d instruments", len(keys))

    def _symbol_from_instrument(self, instrument_key: str) -> Optional[str]:
        for sym, key in self.symbol_to_instrument.items():
            if key == instrument_key:
                return sym
        return None

    def _extract_candle(self, msg: dict) -> tuple[Optional[str], Optional[dict]]:
        """
        Parse websocket payload for a candle-like structure.
        The schema can vary by feed mode; this parser is defensive.
        """
        feeds = msg.get("data", {}).get("feeds", {})
        for instrument_key, payload in feeds.items():
            symbol = self._symbol_from_instrument(instrument_key)
            if not symbol:
                continue

            ohlc = payload.get("ff", {}).get("marketFF", {}).get("ltpc", {})
            if not ohlc:
                continue
            ltp = float(ohlc.get("ltp", 0.0))
            vol = float(ohlc.get("ltq", 0.0) or payload.get("ff", {}).get("marketFF", {}).get("vtt", 0.0))

            # Upstox feed may not emit complete OHLC per tick. We use ltp as all fields fallback.
            candle = {
                "open": ltp,
                "high": ltp,
                "low": ltp,
                "close": ltp,
                "volume": max(vol, 1.0),
            }
            return symbol, candle
        return None, None

    def _parse_message(self, message) -> Optional[dict]:
        """
        Parse websocket payload.
        Upstox V3 commonly sends binary protobuf frames; JSON mode is kept as best-effort.
        """
        if isinstance(message, (bytes, bytearray)):
            if not self._warned_binary_payload:
                self.log.warning(
                    "Received binary market feed payload (likely protobuf). "
                    "Current parser expects JSON. Add protobuf decoder for full live signal processing."
                )
                self._warned_binary_payload = True
            return None

        if not isinstance(message, str):
            return None
        try:
            return json.loads(message)
        except Exception:
            return None

    @torch.no_grad()
    def _predict(self, symbol: str, sequence: np.ndarray) -> float:
        sector = settings.symbol_to_sector.get(symbol, "Market")
        news_vec = self.news_engine.build_news_vector(symbol, sector)
        stock_id = self.symbol_to_id[symbol]

        price_t = torch.tensor(sequence, dtype=torch.float32, device=self.device).unsqueeze(0)
        news_t = torch.tensor(news_vec, dtype=torch.float32, device=self.device).unsqueeze(0)
        stock_t = torch.tensor([stock_id], dtype=torch.long, device=self.device)

        prob = self.model.predict_proba(price_t, news_t, stock_t).item()
        return float(prob)

    def _trade_decision(self, symbol: str, prob: float) -> str:
        if prob >= settings.buy_threshold:
            return "BUY"
        if prob <= settings.sell_threshold:
            return "SELL"
        return "HOLD"

    def _handle_signal(self, symbol: str, side: str, probability: float) -> None:
        atr = self.feature_memory.latest_atr(symbol)
        sequence = self.feature_memory.latest_sequence(symbol)
        if atr is None or sequence is None:
            return
        entry_price = float(sequence[-1][3])

        risk = self.risk_manager.evaluate_trade(
            entry_price=entry_price,
            atr=float(atr),
            side=side,
            confidence=max(probability, 1.0 - probability),
        )
        if not risk.allowed:
            self.log.info("Trade blocked for %s: %s", symbol, risk.reason)
            return

        token = self.symbol_to_instrument.get(symbol, "")
        if not token:
            self.log.warning("Missing instrument token for %s", symbol)
            return

        order = OrderRequest(
            symbol=symbol,
            instrument_token=token,
            side=side,
            quantity=risk.quantity,
            order_type="MARKET",
            trigger_price=0.0,
            price=0.0,
        )
        result = self.order_engine.place_order(order)
        self.log.info("Executed %s %s prob=%.4f result=%s", side, symbol, probability, result)

    def _on_message(self, _: WebSocketApp, message: str) -> None:
        try:
            payload = self._parse_message(message)
            if payload is None:
                return
            symbol, candle = self._extract_candle(payload)
            if not symbol or not candle:
                return

            self.feature_memory.add_candle(symbol, candle)
            sequence = self.feature_memory.latest_sequence(symbol)
            if sequence is None:
                return

            probability = self._predict(symbol, sequence)
            side = self._trade_decision(symbol, probability)
            self.log.info("Signal %s -> prob_up=%.4f action=%s", symbol, probability, side)

            if side != "HOLD":
                self._handle_signal(symbol, side, probability)
        except Exception as exc:
            self.log.error("Message handling failed: %s", exc)

    def _on_error(self, _: WebSocketApp, error: Exception) -> None:
        self.log.error("Websocket error: %s", error)

    def _on_close(self, _: WebSocketApp, close_status_code: int, close_msg: str) -> None:
        self.log.warning("Websocket closed code=%s msg=%s", close_status_code, close_msg)

    def run_forever(self) -> None:
        """Blocking websocket loop."""
        ws_url = settings.upstox_ws_url
        ws_headers = self._headers()
        try:
            ws_url = self._authorized_ws_url()
            # Authorized redirect URI usually embeds auth; extra auth headers are unnecessary.
            ws_headers = []
            self.log.info("Using authorized Upstox websocket URL")
        except Exception as exc:
            self.log.warning("WS authorize endpoint failed, falling back to configured URL: %s", exc)

        self._ws = WebSocketApp(
            ws_url,
            header=ws_headers,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )
        self._ws.run_forever(ping_interval=30, ping_timeout=10)

    def run_in_background(self) -> threading.Thread:
        """Start websocket loop in a daemon thread."""
        th = threading.Thread(target=self.run_forever, daemon=True)
        th.start()
        return th

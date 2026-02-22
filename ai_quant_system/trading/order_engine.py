"""Order execution engine with paper and live modes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict

import requests

from ai_quant_system.config import settings
from ai_quant_system.utils.logger import get_logger


@dataclass
class OrderRequest:
    symbol: str
    instrument_token: str
    side: str
    quantity: int
    order_type: str = "MARKET"
    product: str = "D"
    validity: str = "DAY"
    price: float = 0.0
    trigger_price: float = 0.0


class OrderEngine:
    """Upstox order placement with safe paper-trading fallback."""

    def __init__(self, paper_mode: bool | None = None) -> None:
        self.log = get_logger(self.__class__.__name__)
        self.paper_mode = settings.paper_trading if paper_mode is None else paper_mode
        self.paper_orders: list[Dict] = []

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {settings.upstox_access_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _upstox_place_order(self, req: OrderRequest) -> Dict:
        if not settings.upstox_access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN missing")

        payload = {
            "quantity": req.quantity,
            "product": req.product,
            "validity": req.validity,
            "price": req.price,
            "tag": "ai_quant",
            "instrument_token": req.instrument_token,
            "order_type": req.order_type,
            "transaction_type": req.side.upper(),
            "disclosed_quantity": 0,
            "trigger_price": req.trigger_price,
            "is_amo": False,
        }
        url = f"{settings.upstox_order_base_url}/order/place"
        response = requests.post(url, json=payload, headers=self._headers(), timeout=15)
        response.raise_for_status()
        return response.json()

    def place_order(self, req: OrderRequest) -> Dict:
        """Place order in paper mode by default, live when explicitly disabled."""
        if self.paper_mode:
            record = {
                "mode": "paper",
                "symbol": req.symbol,
                "instrument_token": req.instrument_token,
                "side": req.side,
                "quantity": req.quantity,
                "price": req.price,
                "trigger_price": req.trigger_price,
                "timestamp": datetime.utcnow().isoformat(),
                "status": "SIMULATED_FILLED",
            }
            self.paper_orders.append(record)
            self.log.info("Paper order: %s", record)
            return record

        try:
            result = self._upstox_place_order(req)
            self.log.info("Live order response: %s", result)
            return result
        except Exception as exc:
            self.log.error("Live order failed: %s", exc)
            raise


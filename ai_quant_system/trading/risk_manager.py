"""Risk management and position sizing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

from ai_quant_system.config import settings
from ai_quant_system.utils.logger import get_logger


@dataclass
class RiskDecision:
    allowed: bool
    quantity: int = 0
    stop_loss: Optional[float] = None
    reason: str = ""


class RiskManager:
    """Risk manager with 1% risk-per-trade and daily drawdown checks."""

    def __init__(self, capital: float | None = None) -> None:
        self.log = get_logger(self.__class__.__name__)
        self.initial_capital = capital if capital is not None else settings.initial_capital
        self.current_capital = self.initial_capital
        self.day_start_capital = self.current_capital
        self.day = date.today()

    def _roll_day(self) -> None:
        today = date.today()
        if self.day != today:
            self.day = today
            self.day_start_capital = self.current_capital
            self.log.info("Daily risk budget reset. Capital=%.2f", self.current_capital)

    def update_realized_pnl(self, pnl: float) -> None:
        """Update capital from realized PnL."""
        self._roll_day()
        self.current_capital += float(pnl)

    def daily_drawdown_hit(self) -> bool:
        """Check max daily loss (e.g., 3%)."""
        self._roll_day()
        loss = self.day_start_capital - self.current_capital
        if self.day_start_capital <= 0:
            return True
        dd = loss / self.day_start_capital
        return dd >= settings.max_daily_drawdown

    def evaluate_trade(
        self,
        entry_price: float,
        atr: float,
        side: str,
        confidence: float,
    ) -> RiskDecision:
        """Compute position size and stop loss if allowed."""
        self._roll_day()
        if self.daily_drawdown_hit():
            return RiskDecision(False, reason="Max daily drawdown reached")
        if entry_price <= 0 or atr <= 0:
            return RiskDecision(False, reason="Invalid entry/ATR values")

        risk_budget = self.current_capital * settings.risk_per_trade
        stop_distance = max(atr * settings.atr_stop_multiplier, entry_price * 0.002)
        qty = int(risk_budget / stop_distance)
        if qty <= 0:
            return RiskDecision(False, reason="Computed quantity <= 0")

        # Confidence-sensitive cap to avoid oversized entries.
        qty = int(qty * max(min(confidence, 1.0), 0.25))
        qty = max(qty, 1)

        if side.upper() == "BUY":
            stop_loss = entry_price - stop_distance
        else:
            stop_loss = entry_price + stop_distance

        return RiskDecision(True, quantity=qty, stop_loss=round(stop_loss, 2), reason="OK")


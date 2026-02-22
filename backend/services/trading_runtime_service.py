from __future__ import annotations

from config import settings


class TradingRuntimeService:
    """In-memory trading runtime flags (paper/live)."""

    _paper_mode: bool = bool(settings.trading_paper_mode)

    @classmethod
    def is_paper_mode(cls) -> bool:
        return cls._paper_mode

    @classmethod
    def set_paper_mode(cls, enabled: bool) -> bool:
        cls._paper_mode = bool(enabled)
        return cls._paper_mode


"""Logger factory for consistent formatting across modules."""

from __future__ import annotations

import logging
from typing import Optional

from ai_quant_system.config import settings


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """Create or reuse a configured logger."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    resolved_level = (level or settings.log_level or "INFO").upper()
    logger.setLevel(getattr(logging, resolved_level, logging.INFO))

    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False
    return logger


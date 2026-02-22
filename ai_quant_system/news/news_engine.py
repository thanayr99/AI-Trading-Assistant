"""News fetching, sentiment scoring, and event extraction using FinBERT."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import os
from typing import Dict, List, Optional

import numpy as np
import requests

try:
    from transformers import pipeline
except Exception:  # pragma: no cover - optional runtime dependency
    pipeline = None

from ai_quant_system.config import settings
from ai_quant_system.utils.logger import get_logger

EVENT_KEYWORDS = {
    "earnings": {"earnings", "results", "quarterly", "guidance"},
    "merger": {"merger", "acquisition", "takeover", "deal"},
    "regulation": {"regulation", "regulator", "compliance", "ban"},
    "fraud": {"fraud", "scam", "investigation", "lawsuit"},
    "rate_change": {"rate", "repo", "hike", "cut", "rbi"},
}


@dataclass
class NewsVector:
    stock_sentiment: float
    sector_sentiment: float
    market_sentiment: float
    earnings_flag: float
    merger_flag: float
    regulation_flag: float
    fraud_flag: float
    rate_change_flag: float

    def as_array(self) -> np.ndarray:
        return np.asarray(
            [
                self.stock_sentiment,
                self.sector_sentiment,
                self.market_sentiment,
                self.earnings_flag,
                self.merger_flag,
                self.regulation_flag,
                self.fraud_flag,
                self.rate_change_flag,
            ],
            dtype=np.float32,
        )


class NewsEngine:
    """FinBERT-backed news processor with event tagging."""

    def __init__(self) -> None:
        self.log = get_logger(self.__class__.__name__)
        self._warned_missing_news_key = False
        self._cache_ttl = timedelta(minutes=15)
        self._cache: Dict[str, tuple[datetime, List[dict]]] = {}
        self._rate_limited_until: datetime | None = None
        self.sentiment_pipe = None
        if pipeline is None:
            self.log.warning("transformers is not installed; using neutral sentiment features.")
            return
        try:
            local_only = os.getenv("FINBERT_LOCAL_ONLY", "true").lower() in {"1", "true", "yes", "on"}
            self.sentiment_pipe = pipeline(
                "text-classification",
                model="ProsusAI/finbert",
                tokenizer="ProsusAI/finbert",
                local_files_only=local_only,
            )
        except Exception as exc:
            self.log.warning("FinBERT load failed (%s); using neutral sentiment features.", exc)
            self.sentiment_pipe = None

    def fetch_news(self, query: str, from_date: Optional[str] = None, page_size: int = 30) -> List[dict]:
        """Fetch articles from configured news source."""
        if not settings.news_api_key:
            if not self._warned_missing_news_key:
                self.log.warning("NEWS_API_KEY missing; using neutral news features.")
                self._warned_missing_news_key = True
            return []
        now = datetime.now(timezone.utc)
        cache_key = f"{query}|{from_date or ''}|{page_size}"
        cached = self._cache.get(cache_key)
        if cached:
            cached_at, payload = cached
            if now - cached_at <= self._cache_ttl:
                return payload
        if self._rate_limited_until and now < self._rate_limited_until:
            return cached[1] if cached else []
        params = {
            "q": query,
            "sortBy": "publishedAt",
            "language": "en",
            "pageSize": page_size,
            "apiKey": settings.news_api_key,
        }
        if from_date:
            params["from"] = from_date
        try:
            resp = requests.get(settings.news_api_url, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            articles = data.get("articles", [])
            self._cache[cache_key] = (now, articles)
            return articles
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status == 429:
                self._rate_limited_until = now + timedelta(minutes=5)
                self.log.warning("News API rate-limited (429). Cooling down fetches for 5 minutes.")
                return cached[1] if cached else []
            self.log.error("News fetch failed for query '%s': %s", query, exc)
            return cached[1] if cached else []
        except Exception as exc:
            self.log.error("News fetch failed for query '%s': %s", query, exc)
            return cached[1] if cached else []

    def _sentiment_score(self, text: str) -> float:
        """Convert FinBERT label to signed sentiment score."""
        if not text or self.sentiment_pipe is None:
            return 0.0
        pred = self.sentiment_pipe(text[:512])[0]
        label = pred["label"].lower()
        score = float(pred["score"])
        if "positive" in label:
            return score
        if "negative" in label:
            return -score
        return 0.0

    @staticmethod
    def _event_flags(text: str) -> Dict[str, float]:
        txt = (text or "").lower()
        flags: Dict[str, float] = {}
        for event_name, keys in EVENT_KEYWORDS.items():
            flags[event_name] = 1.0 if any(k in txt for k in keys) else 0.0
        return flags

    def aggregate_sentiment(self, articles: List[dict]) -> tuple[float, Dict[str, float]]:
        """Weighted sentiment and aggregate event flags."""
        if not articles:
            return 0.0, {k: 0.0 for k in EVENT_KEYWORDS}

        sentiment_scores: List[float] = []
        agg_flags = {k: 0.0 for k in EVENT_KEYWORDS}

        now = datetime.now(timezone.utc)
        for article in articles:
            title = article.get("title") or ""
            desc = article.get("description") or ""
            text = f"{title}. {desc}".strip()
            score = self._sentiment_score(text)

            published_raw = article.get("publishedAt")
            decay_weight = 1.0
            if published_raw:
                try:
                    published_dt = datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
                    age_hours = max((now - published_dt).total_seconds() / 3600.0, 0.0)
                    decay_weight = float(np.exp(-age_hours / 24.0))
                except Exception:
                    pass

            sentiment_scores.append(score * decay_weight)

            flags = self._event_flags(text)
            for k, v in flags.items():
                agg_flags[k] = max(agg_flags[k], v)

        sentiment = float(np.mean(sentiment_scores)) if sentiment_scores else 0.0
        return sentiment, agg_flags

    def build_news_vector(self, symbol: str, sector: str) -> np.ndarray:
        """Create [8] vector: stock/sector/market sentiments + event flags."""
        stock_articles = self.fetch_news(f"{symbol} NSE stock")
        sector_articles = self.fetch_news(f"{sector} India stocks")
        market_articles = self.fetch_news("NSE India market Sensex Nifty")

        stock_sentiment, stock_flags = self.aggregate_sentiment(stock_articles)
        sector_sentiment, _ = self.aggregate_sentiment(sector_articles)
        market_sentiment, market_flags = self.aggregate_sentiment(market_articles)

        # Event flags prefer stock-level signals, fallback to market-level if absent.
        merged_flags = {k: max(stock_flags.get(k, 0.0), market_flags.get(k, 0.0)) for k in EVENT_KEYWORDS}

        vector = NewsVector(
            stock_sentiment=stock_sentiment,
            sector_sentiment=sector_sentiment,
            market_sentiment=market_sentiment,
            earnings_flag=merged_flags["earnings"],
            merger_flag=merged_flags["merger"],
            regulation_flag=merged_flags["regulation"],
            fraud_flag=merged_flags["fraud"],
            rate_change_flag=merged_flags["rate_change"],
        )
        return vector.as_array()

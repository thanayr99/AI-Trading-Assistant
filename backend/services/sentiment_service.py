import random


class SentimentService:
    @staticmethod
    def get_market_sentiment(symbol: str) -> dict:
        score = round(random.uniform(0.35, 0.75), 2)
        if score >= 0.65:
            label = "Bullish"
        elif score >= 0.45:
            label = "Neutral"
        else:
            label = "Bearish"
        return {"symbol": symbol, "score": score, "label": label}

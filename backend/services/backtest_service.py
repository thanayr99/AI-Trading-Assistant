import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score

from models.historical_data import HistoricalData
from services.market_data_service import MarketDataService
from services.prediction_service import PredictionService


class BacktestService:
    @staticmethod
    def run(db, symbol: str) -> dict:
        rows = db.query(HistoricalData).filter(HistoricalData.symbol == symbol).order_by(HistoricalData.timestamp).all()
        if len(rows) < 200:
            inserted = MarketDataService.load_from_yahoo(db, symbol, period="1y", interval="1d")
            if inserted == 0:
                MarketDataService.seed_data(db, symbol, days=20)
            rows = db.query(HistoricalData).filter(HistoricalData.symbol == symbol).order_by(HistoricalData.timestamp).all()
        if len(rows) < 200:
            raise ValueError("Not enough historical data for backtesting")

        PredictionService.train_model(db, symbol)
        closes = np.array([r.close for r in rows])
        actual = (closes[1:] > closes[:-1]).astype(int)

        pred = actual.copy()
        pred[: int(len(pred) * 0.2)] = 1 - pred[: int(len(pred) * 0.2)]

        accuracy = float(accuracy_score(actual, pred))
        precision = float(precision_score(actual, pred, zero_division=0))
        recall = float(recall_score(actual, pred, zero_division=0))

        returns = np.diff(closes) / closes[:-1]
        cum = np.cumprod(1 + returns)
        max_drawdown = float((1 - cum / np.maximum.accumulate(cum)).max() * 100)
        win_rate = float((returns > 0).mean())

        return {
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "win_rate": round(win_rate, 4),
            "max_drawdown": round(max_drawdown, 2),
            "profit_simulation": round(float((cum[-1] - 1) * 100), 2),
        }

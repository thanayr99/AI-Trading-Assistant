from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.prediction import Prediction
from routers.auth import get_current_user
from schemas.trading import PredictionResponse
from services.backtest_service import BacktestService
from services.prediction_service import PredictionService
from services.sentiment_service import SentimentService
from services.transformer_prediction_service import TransformerPredictionService

router = APIRouter(tags=["Predictions"])


@router.get("/predict/{symbol}", response_model=PredictionResponse)
def predict(
    symbol: str,
    target_time: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    del user
    try:
        parsed_time = None
        if target_time:
            parsed_time = datetime.fromisoformat(target_time.replace("Z", "+00:00"))
        return PredictionService.predict(db, symbol.upper(), requested_time=parsed_time)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/predict-transformer/{symbol}", response_model=PredictionResponse)
def predict_transformer(
    symbol: str,
    target_time: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    del user
    try:
        parsed_time = None
        if target_time:
            parsed_time = datetime.fromisoformat(target_time.replace("Z", "+00:00"))
        return TransformerPredictionService.predict(db, symbol.upper(), requested_time=parsed_time)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/train/{symbol}")
def train(symbol: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    del user
    try:
        model_path = PredictionService.train_model(db, symbol.upper())
        return {"symbol": symbol.upper(), "status": "trained", "model_path": model_path}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/prediction-history")
def prediction_history(db: Session = Depends(get_db), user=Depends(get_current_user)):
    del user
    return db.query(Prediction).order_by(Prediction.created_at.desc()).limit(200).all()


@router.get("/backtest/{symbol}")
def backtest(symbol: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    del user
    try:
        return BacktestService.run(db, symbol.upper())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/sentiment/{symbol}")
def sentiment(symbol: str, user=Depends(get_current_user)):
    del user
    return SentimentService.get_market_sentiment(symbol.upper())

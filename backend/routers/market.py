from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from routers.auth import get_current_user
from services.market_data_service import MarketDataService
from utils.market_hours import market_session_status
from utils.symbols import normalize_symbol

router = APIRouter(prefix="/market", tags=["Market Data"])


@router.post("/seed/{symbol}")
def seed(symbol: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    del user
    inserted = MarketDataService.seed_data(db, symbol.upper(), days=45)
    return {"inserted": inserted}


@router.post("/yahoo/{symbol}")
def load_yahoo(symbol: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    del user
    inserted = MarketDataService.load_from_yahoo(db, symbol.upper())
    return {"inserted": inserted}


@router.get("/intraday/{symbol}")
def intraday(symbol: str, user=Depends(get_current_user)):
    del user
    canonical = normalize_symbol(symbol)
    return {"symbol": canonical, "data": MarketDataService.get_intraday_series(canonical)}


@router.get("/universe")
def universe(user=Depends(get_current_user)):
    del user
    return {"symbols": MarketDataService.get_universe()}


@router.get("/snapshot")
def snapshot(symbols: str | None = None, user=Depends(get_current_user)):
    del user
    parsed = [normalize_symbol(s) for s in symbols.split(",")] if symbols else None
    return {"data": MarketDataService.get_market_snapshot(parsed)}


@router.get("/session-status")
def session_status(user=Depends(get_current_user)):
    del user
    return market_session_status()

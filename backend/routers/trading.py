from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.trade import Trade
from routers.auth import get_current_user
from schemas.trading import (
    OrderPreviewResponse,
    PlaceOrderRequest,
    TradingSettingsRequest,
    TradingSettingsResponse,
)
from services.trading_runtime_service import TradingRuntimeService
from services.upstox_service import UpstoxService
from utils.market_hours import is_nse_market_open, market_session_status

router = APIRouter(tags=["Trading"])


@router.get("/trading/settings", response_model=TradingSettingsResponse)
def get_trading_settings(user=Depends(get_current_user)):
    del user
    return TradingSettingsResponse(
        paper_mode=TradingRuntimeService.is_paper_mode(),
        broker_configured=UpstoxService.is_configured(),
    )


@router.post("/trading/settings", response_model=TradingSettingsResponse)
def set_trading_settings(payload: TradingSettingsRequest, user=Depends(get_current_user)):
    del user
    mode = TradingRuntimeService.set_paper_mode(payload.paper_mode)
    return TradingSettingsResponse(
        paper_mode=mode,
        broker_configured=UpstoxService.is_configured(),
    )


@router.post("/order-preview", response_model=OrderPreviewResponse)
def order_preview(payload: PlaceOrderRequest, user=Depends(get_current_user)):
    del user
    if payload.order_type != "MARKET" and payload.price <= 0:
        raise HTTPException(status_code=400, detail="Limit/stop orders require price > 0")

    warnings = []
    if payload.order_type == "MARKET" and payload.price <= 0:
        warnings.append("Market order uses live execution price; provided price is treated as reference.")
    if not is_nse_market_open():
        warnings.append("NSE market is currently closed. Live orders will be rejected; paper orders will be queued.")
    warning = " ".join(warnings) if warnings else None

    ref_price = payload.price if payload.price > 0 else 1.0
    notional = float(payload.quantity * ref_price)
    return OrderPreviewResponse(
        instrument_token=payload.instrument_token,
        transaction_type=payload.transaction_type,
        order_type=payload.order_type,
        quantity=payload.quantity,
        price=payload.price,
        estimated_notional=round(notional, 2),
        brokerage_mode="PAPER" if TradingRuntimeService.is_paper_mode() else "LIVE",
        warning=warning,
    )


@router.get("/portfolio")
async def get_portfolio(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if not UpstoxService.is_configured():
        return {
            "user_id": user.id,
            "broker_connected": False,
            "total_investment": 0,
            "total_pnl": 0,
            "positions": 0,
            "message": "Configure UPSTOX_CLIENT_ID and UPSTOX_CLIENT_SECRET in backend/.env",
        }
    try:
        positions_resp = await UpstoxService.request(db, user.id, "GET", "/portfolio/short-term-positions")
        holdings_resp = await UpstoxService.request(db, user.id, "GET", "/portfolio/long-term-holdings")
    except Exception as exc:
        return {
            "user_id": user.id,
            "broker_connected": False,
            "total_investment": 0,
            "total_pnl": 0,
            "positions": 0,
            "message": f"Upstox portfolio fetch failed: {exc}",
        }

    positions = positions_resp.get("data") or []
    holdings = holdings_resp.get("data") or []
    total_investment = sum(float(x.get("buy_value", 0) or 0) for x in holdings)
    total_pnl = sum(float(x.get("pnl", 0) or 0) for x in holdings) + sum(float(x.get("pnl", 0) or 0) for x in positions)
    return {
        "user_id": user.id,
        "broker_connected": True,
        "total_investment": round(total_investment, 2),
        "total_pnl": round(total_pnl, 2),
        "positions": len(positions),
    }


@router.get("/holdings")
async def get_holdings(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if not UpstoxService.is_configured():
        return []
    try:
        response = await UpstoxService.request(db, user.id, "GET", "/portfolio/long-term-holdings")
        return response.get("data") or []
    except Exception as exc:
        return []


@router.post("/place-order")
async def place_order(payload: PlaceOrderRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    valid_order_types = {"MARKET", "LIMIT", "STOP_LOSS"}
    if payload.order_type not in valid_order_types:
        raise HTTPException(status_code=400, detail="Invalid order_type")
    if payload.transaction_type not in {"BUY", "SELL"}:
        raise HTTPException(status_code=400, detail="Invalid transaction_type")
    if payload.order_type in {"LIMIT", "STOP_LOSS"} and payload.price <= 0:
        raise HTTPException(status_code=400, detail="price must be > 0 for LIMIT/STOP_LOSS")

    upstream_payload = {
        "instrument_token": payload.instrument_token,
        "quantity": payload.quantity,
        "order_type": payload.order_type,
        "transaction_type": payload.transaction_type,
        "product": payload.product,
        "validity": payload.validity,
        "price": payload.price,
        "trigger_price": payload.trigger_price,
        "is_amo": False,
    }

    market_open = is_nse_market_open()
    response = {"mode": "paper", "message": "Simulated order placement"}
    status = "SIMULATED"
    if not TradingRuntimeService.is_paper_mode():
        if not market_open:
            session = market_session_status()
            raise HTTPException(
                status_code=400,
                detail=f"NSE market is closed. Next open at {session['opens_at']}.",
            )
        if not UpstoxService.is_configured():
            raise HTTPException(status_code=400, detail="Broker not configured for live trading")
        try:
            response = await UpstoxService.request(
                db,
                user.id,
                "POST",
                "/order/place",
                json=upstream_payload,
                order_api=True,
            )
            status = "PLACED"
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Upstox place order failed: {exc}") from exc
    else:
        if not market_open:
            response = {"mode": "paper", "message": "Simulated order queued until market open"}
            status = "QUEUED_MARKET_CLOSED"

    trade = Trade(
        user_id=user.id,
        symbol=payload.instrument_token.upper(),
        quantity=payload.quantity,
        order_type=payload.order_type,
        price=payload.price,
        status=status,
    )
    db.add(trade)
    db.commit()
    db.refresh(trade)
    return {
        "local_order_id": trade.id,
        "status": trade.status,
        "transaction_type": payload.transaction_type,
        "paper_mode": TradingRuntimeService.is_paper_mode(),
        "upstox": response,
    }


@router.get("/order-history")
async def order_history(db: Session = Depends(get_db), user=Depends(get_current_user)):
    local_rows = db.query(Trade).filter(Trade.user_id == user.id).order_by(Trade.created_at.desc()).limit(100).all()
    if TradingRuntimeService.is_paper_mode() or not UpstoxService.is_configured():
        return local_rows
    try:
        response = await UpstoxService.request(db, user.id, "GET", "/order/retrieve-all")
        remote_rows = response.get("data") or []
        return remote_rows if remote_rows else local_rows
    except Exception:
        return local_rows

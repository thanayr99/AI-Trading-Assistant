from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import get_db
from routers.auth import get_current_user
from services.upstox_service import UpstoxService

router = APIRouter(prefix="/upstox", tags=["Upstox"])


@router.get("/login-url")
def upstox_login_url(user=Depends(get_current_user)):
    return {"url": UpstoxService.auth_url(user.id)}


@router.get("/login")
def upstox_login(user=Depends(get_current_user)):
    return RedirectResponse(UpstoxService.auth_url(user.id))


@router.get("/callback")
async def upstox_callback(code: str, state: str, db: Session = Depends(get_db)):
    try:
        user_id = UpstoxService.parse_user_id_from_state(state)
        await UpstoxService.exchange_code_for_token(db, user_id, code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"OAuth exchange failed: {exc}") from exc
    return {"message": "Upstox connected successfully"}


@router.post("/refresh")
async def refresh_upstox_token(db: Session = Depends(get_db), user=Depends(get_current_user)):
    try:
        token = await UpstoxService.refresh_token(db, user.id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"access_token": token}


@router.get("/search-instruments")
async def search_instruments(q: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    try:
        response = await UpstoxService.request(
            db,
            user.id,
            "GET",
            "/search/instruments",
            params={"query": q},
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Upstox instrument search failed: {exc}") from exc
    return response.get("data") or []

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models.trade import Trade
from models.user import User
from routers.auth import get_current_user

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/analytics")
def analytics(db: Session = Depends(get_db), user=Depends(get_current_user)):
    del user
    users = db.query(User).count()
    trades = db.query(Trade).count()
    return {
        "total_users": users,
        "total_trades": trades,
        "avg_trades_per_user": round((trades / users), 2) if users else 0,
    }

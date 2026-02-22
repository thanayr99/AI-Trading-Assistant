from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy.orm import Session

from config import settings
from models.upstox_token import UpstoxToken
from utils.crypto import decrypt_value, encrypt_value
from utils.security import create_access_token, decode_access_token


class UpstoxService:
    @staticmethod
    def is_configured() -> bool:
        return bool(settings.upstox_client_id and settings.upstox_client_secret)

    @staticmethod
    def _state_token(user_id: int) -> str:
        return create_access_token(subject=str(user_id), expires_delta=timedelta(minutes=10))

    @classmethod
    def auth_url(cls, user_id: int) -> str:
        state = cls._state_token(user_id)
        return (
            f"{settings.upstox_auth_url}?response_type=code&client_id={settings.upstox_client_id}"
            f"&redirect_uri={settings.upstox_redirect_uri}&state={state}"
        )

    @staticmethod
    def parse_user_id_from_state(state: str) -> int:
        payload = decode_access_token(state)
        if not payload or "sub" not in payload:
            raise ValueError("Invalid or expired OAuth state")
        return int(payload["sub"])

    @staticmethod
    async def exchange_code_for_token(db: Session, user_id: int, code: str) -> UpstoxToken:
        payload = {
            "code": code,
            "client_id": settings.upstox_client_id,
            "client_secret": settings.upstox_client_secret,
            "redirect_uri": settings.upstox_redirect_uri,
            "grant_type": "authorization_code",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(settings.upstox_token_url, data=payload)
            response.raise_for_status()
            data = response.json()

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(data.get("expires_in", 3600)))
        token_row = db.query(UpstoxToken).filter(UpstoxToken.user_id == user_id).first()
        if not token_row:
            token_row = UpstoxToken(user_id=user_id, access_token="", refresh_token="", expires_at=expires_at)
            db.add(token_row)

        token_row.access_token = encrypt_value(data["access_token"])
        token_row.refresh_token = encrypt_value(data.get("refresh_token", ""))
        token_row.expires_at = expires_at
        db.commit()
        db.refresh(token_row)
        return token_row

    @staticmethod
    async def refresh_token(db: Session, user_id: int) -> str:
        token_row = db.query(UpstoxToken).filter(UpstoxToken.user_id == user_id).first()
        if not token_row:
            raise ValueError("No Upstox token configured")

        payload = {
            "client_id": settings.upstox_client_id,
            "client_secret": settings.upstox_client_secret,
            "grant_type": "refresh_token",
            "refresh_token": decrypt_value(token_row.refresh_token),
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(settings.upstox_token_url, data=payload)
            response.raise_for_status()
            data = response.json()

        token_row.access_token = encrypt_value(data["access_token"])
        token_row.expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(data.get("expires_in", 3600)))
        db.commit()
        return decrypt_value(token_row.access_token)

    @staticmethod
    async def get_valid_access_token(db: Session, user_id: int) -> str:
        token_row = db.query(UpstoxToken).filter(UpstoxToken.user_id == user_id).first()
        if not token_row:
            raise ValueError("No Upstox token found")
        if token_row.expires_at <= datetime.now(timezone.utc):
            return await UpstoxService.refresh_token(db, user_id)
        return decrypt_value(token_row.access_token)

    @staticmethod
    async def request(
        db: Session,
        user_id: int,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json: dict | None = None,
        order_api: bool = False,
    ) -> dict:
        if not UpstoxService.is_configured():
            raise ValueError("Upstox credentials are not configured in backend/.env")
        token = await UpstoxService.get_valid_access_token(db, user_id)
        base = settings.upstox_order_base_url if order_api else settings.upstox_base_url
        url = f"{base.rstrip('/')}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(method.upper(), url, headers=headers, params=params, json=json)
            response.raise_for_status()
            return response.json()

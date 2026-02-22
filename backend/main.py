from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from config import settings
from database import Base, engine
from routers import admin, ai, auth, market, predict, trading, upstox
from services.scheduler import start_scheduler
from utils.logging import configure_logging
from websocket.price_ws import router as websocket_router

limiter = Limiter(key_func=get_remote_address)


def rate_limit_handler(_, __):
    return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})


def build_allowed_origins() -> list[str]:
    origins = {settings.frontend_url}
    parsed = urlparse(settings.frontend_url)
    if parsed.hostname == "localhost":
        origins.add(settings.frontend_url.replace("localhost", "127.0.0.1"))
    if parsed.hostname == "127.0.0.1":
        origins.add(settings.frontend_url.replace("127.0.0.1", "localhost"))
    return list(origins)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    Base.metadata.create_all(bind=engine)
    start_scheduler()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=build_allowed_origins(),
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(upstox.router)
app.include_router(trading.router)
app.include_router(predict.router)
app.include_router(market.router)
app.include_router(admin.router)
app.include_router(ai.router)
app.include_router(websocket_router)


@app.get("/")
def health_check():
    return {
        "app": settings.app_name,
        "status": "ok",
        "disclaimer": "This platform provides AI-based predictions for educational purposes only. It does not guarantee profits. Users trade at their own risk.",
    }

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI Trading Assistant"
    env: str = "development"
    secret_key: str = "change-this-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    database_url: str = "mysql+pymysql://root:password@localhost:3306/ai_trading"

    frontend_url: str = "http://localhost:5173"

    upstox_client_id: str = ""
    upstox_client_secret: str = ""
    upstox_redirect_uri: str = "http://localhost:8000/upstox/callback"
    upstox_auth_url: str = "https://api.upstox.com/v2/login/authorization/dialog"
    upstox_token_url: str = "https://api.upstox.com/v2/login/authorization/token"
    upstox_base_url: str = "https://api.upstox.com/v2"
    upstox_order_base_url: str = "https://api-hft.upstox.com/v2"
    news_api_url: str = "https://newsapi.org/v2/everything"
    news_api_key: str = ""
    trading_paper_mode: bool = True

    encryption_key: str = ""

    class Config:
        env_file = ".env"


settings = Settings()

from pydantic import BaseModel, Field
from typing import Optional


class PlaceOrderRequest(BaseModel):
    instrument_token: str = Field(..., min_length=3, max_length=120)
    quantity: int = Field(..., gt=0)
    order_type: str
    transaction_type: str
    product: str = "D"
    validity: str = "DAY"
    price: float = Field(default=0, ge=0)
    trigger_price: float = Field(default=0, ge=0)


class TradingSettingsRequest(BaseModel):
    paper_mode: bool


class TradingSettingsResponse(BaseModel):
    paper_mode: bool
    broker_configured: bool


class OrderPreviewResponse(BaseModel):
    instrument_token: str
    transaction_type: str
    order_type: str
    quantity: int
    price: float
    estimated_notional: float
    brokerage_mode: str
    warning: str | None = None


class PredictionResponse(BaseModel):
    symbol: str
    prediction: str
    probability: float
    confidence: str
    risk_level: str
    current_price: Optional[float] = None
    predicted_price: Optional[float] = None
    expected_change_amount: Optional[float] = None
    expected_change_pct: Optional[float] = None
    model_source: Optional[str] = None
    requested_time: Optional[str] = None
    predicted_for: Optional[str] = None

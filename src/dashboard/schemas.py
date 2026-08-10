from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator


class HoldingItemResponse(BaseModel):
    asset_code: str
    asset_type: str
    quantity: str
    cost_basis: str
    current_price: str
    current_value: str
    pnl: str
    pnl_pct: float
    weight: float
    net_pnl: str = "0"
    net_pnl_pct: float = 0.0
    buy_valor_days: int = 0
    sell_valor_days: int = 0
    stopaj_rate: float = 0.0


class PortfolioResponse(BaseModel):
    total_value: str
    total_cost: str
    total_return: str
    total_return_pct: float
    holdings: list[HoldingItemResponse | dict[str, Any]]
    allocation: dict[str, float]
    cash_balance: str = "0"
    pending_cash: str = "0"
    pending_settlements: list[dict[str, Any]] = []


class SignalResponse(BaseModel):
    id: str
    signal_type: str
    asset_code: str
    action: str
    confidence: int
    message: str
    created_at: str
    is_active: bool
    details: dict[str, Any] | None = None


class MarketResponse(BaseModel):
    prices: dict[str, str]
    policy_rate: str
    last_updated: str


class TradeRequest(BaseModel):
    asset_code: str = Field(max_length=20, pattern=r"^[A-Za-z0-9_]+$")
    asset_type: str = Field(max_length=20)
    action: str = Field(pattern=r"^(BUY|SELL)$")
    quantity: str = Field(max_length=30)
    price: str = Field(max_length=30)
    notes: str = Field(default="", max_length=500)
    timestamp: str | None = Field(default=None, max_length=30)

    @field_validator("quantity", "price")
    @classmethod
    def validate_decimal(cls, v: str) -> str:
        from decimal import InvalidOperation

        try:
            d = Decimal(v)
            if d <= 0:
                raise ValueError("Değer pozitif olmalı")
            return v
        except InvalidOperation:
            raise ValueError("Geçerli bir sayı giriniz")

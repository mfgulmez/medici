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
    strategy_profile_id: str | None = None
    parameter_hash: str | None = None
    trigger_metrics: dict[str, float] | None = None
    details: dict[str, Any] | None = None


class SignalAuditTrailResponse(BaseModel):
    signal_id: str
    asset_code: str
    signal_type: str
    action: str
    confidence: int
    strategy_profile_id: str | None = None
    parameter_hash: str
    trigger_metrics: dict[str, float] = Field(default_factory=dict)
    created_at: str
    is_active: bool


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


class BalanceResponse(BaseModel):
    balance: str


class BalanceSetRequest(BaseModel):
    amount: float | str


class BalanceSetResponse(BaseModel):
    status: str
    balance: str


class TradeResponse(BaseModel):
    status: str
    trade_id: str


class TradeItemResponse(BaseModel):
    id: str | None = None
    asset_code: str
    asset_type: str
    action: str
    quantity: str
    price: str
    timestamp: str | None = None
    notes: str = ""


class PerformanceSnapshotResponse(BaseModel):
    timestamp: str
    total_value: str
    daily_pnl: str


class RebalanceOrderResponse(BaseModel):
    asset_code: str
    action: str
    amount: str
    current_weight: float
    target_weight: float
    reason: str


class FundDetailResponse(BaseModel):
    fund_code: str
    title: str
    price: str
    buy_valor_days: int
    sell_valor_days: int
    stopaj_rate: float


class MarketSearchItemResponse(BaseModel):
    value: str
    label: str
    type: str


class SyncStatusConfigResponse(BaseModel):
    imap_host: str
    imap_port: int
    imap_username: str
    imap_password: str
    auto_apply_trades: bool
    email_sync_interval_minutes: int


class SyncLogResponse(BaseModel):
    id: str | int | None = None
    source: str
    status: str
    started_at: str
    completed_at: str | None = None
    summary: str
    error_detail: str | None = None
    timestamp: str | None = None


class SyncStatusResponse(BaseModel):
    last_run: SyncLogResponse | None = None
    config: SyncStatusConfigResponse


class PendingTradeResponse(BaseModel):
    id: str
    asset_code: str
    asset_type: str
    action: str
    quantity: str
    price: str
    date: str
    source: str
    status: str
    created_at: str | None = None


class KapDisclosureResponse(BaseModel):
    id: str
    disclosure_index: int
    stock_code: str
    company_name: str
    subject: str
    summary: str
    publish_date: str
    disclosure_class: str
    event_type: str
    sentiment: str
    impact_score: float
    summary_tr: str
    urgency: str
    is_processed: bool


class HistoricalPricePoint(BaseModel):
    date: str
    price: str


class HistoricalPriceResponse(BaseModel):
    data: list[HistoricalPricePoint]


class MarketUniverseResponse(BaseModel):
    id: str
    name: str
    category: str
    description: str
    asset_count: int
    assets: list[str]
    default_rebalance_frequency: str = "monthly"


class ModelPortfolioCreateRequest(BaseModel):
    name: str
    source_study_id: str | None = None
    taxonomy_bounds: dict[str, dict[str, float]] = Field(default_factory=dict)
    asset_weights: dict[str, dict[str, Any]] = Field(default_factory=dict)
    rebalance_drift_threshold: float = 0.05
    is_active: bool = False


class ModelPortfolioResponse(BaseModel):
    id: str
    name: str
    source_study_id: str | None = None
    taxonomy_bounds: dict[str, dict[str, float]]
    asset_weights: dict[str, dict[str, Any]]
    rebalance_drift_threshold: float
    is_active: bool
    created_at: str
    updated_at: str


class ModelPortfolioListResponse(BaseModel):
    items: list[ModelPortfolioResponse]
    active_portfolio_id: str | None = None

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any


class ExecutionStatus(str, Enum):
    PENDING = "PENDING"
    EXECUTED = "EXECUTED"
    REJECTED = "REJECTED"
    QUEUED = "QUEUED"
    CANCELLED = "CANCELLED"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    TRAILING_STOP = "TRAILING_STOP"


class OrderOrigin(str, Enum):
    TACTICAL_ALPHA = "TACTICAL_ALPHA"
    MODEL_REBALANCE = "MODEL_REBALANCE"
    CIRCUIT_BREAKER_EXIT = "CIRCUIT_BREAKER_EXIT"
    EMERGENCY_STOP = "EMERGENCY_STOP"
    NET_CONSOLIDATED = "NET_CONSOLIDATED"


class AssetType(str, Enum):
    MONEY_MARKET = "MONEY_MARKET"
    EQUITY = "EQUITY"
    FOREIGN_EQUITY = "FOREIGN_EQUITY"
    FIXED_INCOME = "FIXED_INCOME"
    GOLD = "GOLD"
    DEPOSIT = "DEPOSIT"
    CASH = "CASH"
    IPO = "IPO"
    CURRENCY = "CURRENCY"
    TEFAS_FUND = "TEFAS_FUND"
    BES_FUND = "BES_FUND"


class TradeAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class SignalType(str, Enum):
    DIP_BUY = "DIP_BUY"
    PROFIT_TAKE = "PROFIT_TAKE"
    REBALANCE = "REBALANCE"
    SMA_CROSSOVER = "SMA_CROSSOVER"
    RSI = "RSI"
    RATE_CUT = "RATE_CUT"
    IPO_ALERT = "IPO_ALERT"
    CEILING_BREAK = "CEILING_BREAK"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"
    KAP_ALERT = "KAP_ALERT"
    MACD_CROSSOVER = "MACD_CROSSOVER"
    BOLLINGER_BAND = "BOLLINGER_BAND"
    STOP_LOSS = "STOP_LOSS"
    TIME_EXIT = "TIME_EXIT"
    MONEY_FLOW = "MONEY_FLOW"
    FUNDAMENTAL_VALUE = "FUNDAMENTAL_VALUE"


class MarketRegime(str, Enum):
    NEUTRAL = "NEUTRAL"
    BULL = "BULL"
    BEAR = "BEAR"


@dataclass(frozen=True)
class PricePoint:
    date: date
    price: Decimal
    high: Decimal | None = None
    low: Decimal | None = None
    volume: int | None = None


@dataclass
class Holding:
    asset_code: str
    asset_type: AssetType
    quantity: Decimal
    cost_basis: Decimal
    purchase_date: date


@dataclass
class Trade:
    asset_code: str
    asset_type: AssetType
    action: TradeAction
    quantity: Decimal
    price: Decimal
    date: datetime
    notes: str = ""
    id: str | None = field(default_factory=lambda: uuid.uuid4().hex)


@dataclass(frozen=True)
class PriceSnapshot:
    asset_code: str
    price: Decimal
    timestamp: datetime


@dataclass
class Signal:
    signal_type: SignalType
    asset_code: str
    action: TradeAction
    confidence: int
    message: str
    created_at: datetime
    is_active: bool = True
    id: str | None = field(default_factory=lambda: uuid.uuid4().hex)
    quantity_ratio: Decimal = Decimal("1.0")
    strategy_profile_id: str | None = None
    parameter_hash: str = ""
    trigger_metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class PortfolioSnapshot:
    timestamp: datetime
    total_value: Decimal
    holdings: dict[str, Decimal]
    allocation: dict[str, float]
    daily_pnl: Decimal


@dataclass
class Order:
    asset_code: str
    action: TradeAction
    amount: Decimal
    reason: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    execution_notes: str = ""
    order_type: OrderType = OrderType.MARKET
    limit_price: Decimal | None = None
    stop_price: Decimal | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    origin: OrderOrigin = OrderOrigin.TACTICAL_ALPHA
    signal_id: str | None = None
    strategy_profile_id: str | None = None
    parameter_hash: str = ""
    parent_order_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class OrderResult:
    success: bool
    message: str
    executed_price: Decimal | None = None


@dataclass(frozen=True)
class AllocationTarget:
    asset_code: str
    asset_type: AssetType
    target_weight: float
    min_weight: float
    max_weight: float
    buy_valor_days: int = 0
    sell_valor_days: int = 0
    stopaj_rate: Decimal = Decimal("0.0")


@dataclass
class KAPDisclosure:
    disclosure_index: int
    stock_code: str
    company_name: str
    subject: str
    summary: str
    publish_date: datetime
    disclosure_class: str
    event_type: str
    sentiment: str
    impact_score: float
    summary_tr: str
    urgency: str
    is_processed: bool = False
    id: str | None = field(default_factory=lambda: uuid.uuid4().hex)


class UserTier(str, Enum):
    FREE = "free"
    PRO = "pro"
    ADMIN = "admin"


class SubscriptionStatus(str, Enum):
    TRIALING = "trialing"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    EXPIRED = "expired"


@dataclass
class User:
    id: str
    email: str
    password_hash: str
    name: str
    tier: UserTier = UserTier.FREE
    subscription_status: SubscriptionStatus = SubscriptionStatus.TRIALING
    trial_ends_at: datetime | None = None
    current_period_ends_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass(frozen=True)
class CorporateAction:
    asset_code: str
    effective_date: date
    action_type: str  # "SPLIT", "REVERSE_SPLIT", "DIVIDEND"
    split_factor: Decimal  # e.g. Decimal("10000.0") for 10,000:1 split


class AnomalyType(str, Enum):
    SINGLE_DAY_SPIKE = "SINGLE_DAY_SPIKE"
    STATUTORY_VIOLATION = "STATUTORY_VIOLATION"
    MULTI_DAY_ANOMALY = "MULTI_DAY_ANOMALY"
    UNRECORDED_SPLIT = "UNRECORDED_SPLIT"


class AnomalyResolution(str, Enum):
    AUTO_CORRECTED = "AUTO_CORRECTED"
    QUARANTINED = "QUARANTINED"
    CONFIRMED_SPLIT = "CONFIRMED_SPLIT"
    FEED_HALTED = "FEED_HALTED"


@dataclass
class PriceAnomalyRecord:
    id: str
    asset_code: str
    asset_type: AssetType
    anomaly_date: date
    raw_price: Decimal
    imputed_price: Decimal
    z_score: float
    anomaly_type: AnomalyType
    resolution: AnomalyResolution
    details: str
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class MarketUniverseItem:
    id: str
    name: str
    category: str  # "BIST_EQUITY" | "TEFAS_FUND" | "COMMODITY_FX" | "MIXED"
    description: str
    asset_count: int
    assets: list[str]
    default_rebalance_frequency: str = "monthly"


class AssetTaxonomy(str, Enum):
    BIST_EQUITY = "BIST_EQUITY"
    TEFAS_VARIABLE = "TEFAS_VARIABLE"
    DEFENSIVE_MACRO = "DEFENSIVE_MACRO"
    TEFAS_MONEY_MARKET = "TEFAS_MONEY_MARKET"
    COMMODITY_METALS = "COMMODITY_METALS"


@dataclass(frozen=True)
class TaxonomyPresetProfile:
    taxonomy: AssetTaxonomy
    name: str
    description: str
    rsi_oversold: int
    dip_buy_atr_multiplier: float
    profit_take_atr_multiplier: float
    profit_take_ratio: float
    trailing_stop_atr_multiplier: float
    sma_short: int
    sma_long: int
    cooldown_days: int
    execution_model: str = (
        "INTRADAY_BAR"  # "INTRADAY_BAR" | "FORWARD_NAV_T1" | "HYBRID_SETTLEMENT"
    )
    settlement_lag_days: int = 2


@dataclass
class ProductionGateReport:
    is_production_ready: bool
    dsr_p_value: float
    dsr_passed: bool
    wfe: float | None
    wfe_passed: bool
    plateau_breadth: float
    plateau_passed: bool
    cliff_risk: float
    cliff_passed: bool
    trade_count: int
    trade_count_passed: bool
    rejection_reasons: list[str] = field(default_factory=list)


@dataclass
class CircuitBreakerConfig:
    enabled: bool = True
    max_trailing_drawdown_pct: float = 5.0
    liquidation_target: str = "TIV"
    lockout_days: int = 10


class CircuitBreakerStatus(str, Enum):
    NORMAL = "NORMAL"
    CIRCUIT_BREAKER_ACTIVE = "CIRCUIT_BREAKER_ACTIVE"
    COOLING_DOWN = "COOLING_DOWN"


class StrategyProfileStatus(str, Enum):
    STAGED = "STAGED"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


@dataclass
class StrategyProfile:
    id: str
    name: str
    taxonomy: AssetTaxonomy
    status: StrategyProfileStatus
    params: dict[str, Any]
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    source_study_id: str | None = None
    dsr_p_value: float | None = None
    wfe: float | None = None
    plateau_breadth: float | None = None
    cliff_risk: float | None = None
    promoted_at: datetime | None = None
    promoted_by: str | None = None
    baseline_daily_returns: list[float] = field(default_factory=list)


@dataclass
class ShadowHolding:
    profile_id: str
    asset_code: str
    quantity: Decimal
    cost_basis: Decimal
    updated_at: datetime


@dataclass
class ShadowSnapshot:
    id: str
    profile_id: str
    snapshot_date: date
    portfolio_value: Decimal
    cash_balance: Decimal
    daily_return: float
    tracking_error: float
    is_drift_detected: bool = False


@dataclass
class ShadowTrade:
    id: str
    profile_id: str
    trade_date: date
    asset_code: str
    action: str
    quantity: float
    price: float
    simulated_price: float
    slippage_pct: float
    amount: float


@dataclass
class ModelDriftReport:
    profile_id: str
    is_drift_detected: bool
    current_tracking_error: float
    max_tracking_error_threshold: float
    average_slippage_pct: float
    days_evaluated: int
    recommendation: str


@dataclass
class KillSwitchState:
    is_tripped: bool
    tripped_at: datetime | None = None
    tripped_by: str | None = None
    reason: str | None = None


@dataclass
class ModelPortfolio:
    id: str
    name: str
    source_study_id: str | None = None
    taxonomy_bounds: dict[str, dict[str, float]] = field(default_factory=dict)
    asset_weights: dict[str, dict[str, Any]] = field(default_factory=dict)
    rebalance_drift_threshold: float = 0.05
    is_active: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

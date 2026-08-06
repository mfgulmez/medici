import os
from pydantic import BaseModel, Field, field_validator
from datetime import date
from typing import Dict, List, Optional, Any
from decimal import Decimal

from src.core.models import Signal


def get_default_risk_free_rate() -> float:
    return float(os.getenv("MEDICI_RISK_FREE_RATE", "0.425"))


def get_default_inflation_rate() -> float:
    return float(os.getenv("MEDICI_INFLATION_RATE", "0.50"))


def get_default_cash_yield_rate() -> float:
    return float(os.getenv("MEDICI_CASH_YIELD_RATE", "0.40"))


# --- Benchmark Configuration ---

# All investable fund categories for comprehensive benchmarking
BENCHMARK_FUNDS = {
    "IPB": "Para Piyasası (Risk-free proxy)",
    "TIE": "BIST Hisse Senedi",
    "TTE": "BIST Teknoloji/Büyüme",
    "AFA": "Yabancı Hisse (Global)",
    "YAY": "Yabancı Hisse (ABD)",
    "AYA": "BIST Değer/Defansif",
    "IPV": "Eurobond/Sabit Getiri",
    "GLD": "Altın",
    "TCA": "Karma/Balanced",
}

# TEFAS settlement days and stopaj are now in src.core.taxonomy


# --- Walk-Forward Presets for Turkish Market ---

WALK_FORWARD_PRESETS = {
    "turkey_standard": {"train_months": 4, "test_months": 1},
    "turkey_aggressive": {"train_months": 3, "test_months": 1},
    "turkey_conservative": {"train_months": 6, "test_months": 2},
}


class BacktestConfig(BaseModel):
    start_date: date
    end_date: date
    initial_capital: Decimal = Decimal("100000.0")
    use_kelly: bool = True
    use_atr: bool = True
    bist_slippage_pct: Decimal = Decimal("0.001")  # 0.1%
    bist_commission_pct: Decimal = Decimal("0.0005")  # 0.05%
    tefas_commission_pct: Decimal = Decimal("0.0")
    initial_holdings: Dict[str, Decimal] = Field(default_factory=dict)

    # Risk-free rate — single source of truth (annual, e.g. 0.425 = 42.5%)
    risk_free_rate: float = Field(default_factory=get_default_risk_free_rate)

    # Benchmark funds to compare against
    benchmark_tickers: List[str] = Field(
        default_factory=lambda: list(BENCHMARK_FUNDS.keys())
    )

    # Walk-forward configuration
    walk_forward_preset: str = "turkey_standard"

    # Enable valör (settlement delay) simulation
    simulate_valor: bool = True

    # Enable stopaj (withholding tax) simulation
    simulate_stopaj: bool = True

    # Enable RiskManager integration
    enable_risk_manager: bool = True
    max_asset_weight: float = 0.15

    # Margin & Shorting
    allow_margin: bool = False
    margin_interest_rate: float = 0.60  # 60% annual margin interest

    # Cash Yield / PPF Accrual integration (40% annual net PPF return by default)
    accrue_cash_yield: bool = True
    cash_yield_annual_rate: float = Field(default_factory=get_default_cash_yield_rate)

    # Inflation rate for Real Return calculations (e.g. 0.50 = 50% annual inflation)
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)

    @field_validator(
        "risk_free_rate",
        "cash_yield_annual_rate",
        "inflation_annual_rate",
        mode="before",
    )
    @classmethod
    def validate_rates(cls, v):
        from src.core.utils import normalize_rate

        try:
            return float(normalize_rate(v))
        except (ValueError, TypeError):
            return v


class TradeRecord(BaseModel):
    """Detailed trade record with cost breakdown."""

    asset_code: str
    action: str  # BUY or SELL
    quantity: Decimal
    execution_price: Decimal
    base_price: Decimal
    slippage: Decimal = Decimal("0")
    commission: Decimal = Decimal("0")
    stopaj: Decimal = Decimal("0")
    net_proceeds: Decimal = Decimal("0")
    trade_date: str
    settlement_date: Optional[str] = None
    pnl: Optional[Decimal] = None


class DailySnapshot(BaseModel):
    date: str
    total_value: Decimal
    cash: Decimal
    pending_cash: Decimal = Decimal("0")  # Unsettled proceeds
    holdings: Dict[str, Decimal]  # asset_code -> quantity
    active_signals: int
    regime: Optional[str] = None  # BULL/NEUTRAL/BEAR


class BacktestResult(BaseModel):
    config: BacktestConfig
    final_value: Decimal
    total_return_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    daily_snapshots: List[DailySnapshot]
    total_trades_executed: int
    error_log: List[str] = Field(default_factory=list)

    # Real Returns (Inflation adjusted)
    real_total_return_pct: Optional[float] = None
    real_cagr: Optional[float] = None
    cagr: Optional[float] = None

    # Extended metrics (populated by PerformanceMetrics)
    sortino_ratio: Optional[float] = None
    calmar_ratio: Optional[float] = None
    alpha: Optional[float] = None
    beta: Optional[float] = None
    r_squared: Optional[float] = None
    information_ratio: Optional[float] = None
    tracking_error: Optional[float] = None
    var_95: Optional[float] = None
    cvar_95: Optional[float] = None
    omega_ratio: Optional[float] = None
    profit_factor: Optional[float] = None
    win_rate: Optional[float] = None
    expectancy: Optional[float] = None
    max_consecutive_wins: Optional[int] = None
    max_consecutive_losses: Optional[int] = None
    max_drawdown_duration_days: Optional[int] = None
    max_drawdown_recovery_days: Optional[int] = None

    # Benchmark comparison metrics (per benchmark)
    benchmark_metrics: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    benchmark_curves: Dict[str, List[float]] = Field(default_factory=dict)

    # Trade details
    trade_log: List[TradeRecord] = Field(default_factory=list)

    # Time-series rolling metrics & advanced analytics (Faz 2)
    rolling_sharpe: List[float] = Field(default_factory=list)
    rolling_drawdown: List[float] = Field(default_factory=list)
    rolling_beta: List[float] = Field(default_factory=list)
    monthly_returns: Dict[int, Dict[int, Optional[float]]] = Field(default_factory=dict)
    return_distribution: Dict[str, float] = Field(default_factory=dict)
    trade_summary: Dict[str, Any] = Field(default_factory=dict)


class WalkForwardWindow(BaseModel):
    window_id: int
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    best_params: Dict[str, Any]
    train_return_pct: float
    train_sharpe: float
    test_return_pct: float
    test_sharpe: float
    test_max_dd_pct: float
    test_trades_count: int


class WalkForwardResult(BaseModel):
    preset_name: str
    train_months: int
    test_months: int
    windows: List[WalkForwardWindow]
    total_oos_return_pct: float
    avg_is_return_pct: float
    avg_oos_return_pct: float
    wfe: float  # Walk-Forward Efficiency = avg_oos / avg_is
    is_robust: bool  # wfe > 0.5 and total_oos_return_pct > 0
    combined_oos_snapshots: List[DailySnapshot] = Field(default_factory=list)

    @property
    def wfe_ratio(self) -> float:
        return self.wfe

    @property
    def in_sample_return_pct(self) -> float:
        return self.avg_is_return_pct

    @property
    def out_of_sample_return_pct(self) -> float:
        return self.avg_oos_return_pct


class OptimizationResult(BaseModel):
    best_params: Dict[str, Any]
    best_score: float
    objective: str  # sharpe, sortino, calmar, return
    method: str  # grid, walk_forward, random_search
    total_combinations_tested: int
    execution_time_seconds: float
    all_results: List[Dict[str, Any]] = Field(default_factory=list)
    walk_forward_result: Optional[WalkForwardResult] = None
    stability_score: Optional[float] = None
    p_value: Optional[float] = None
    is_statistically_significant: Optional[bool] = None
    top_candidates: List[Dict[str, Any]] = Field(default_factory=list)


class StabilityReport(BaseModel):
    best_params: Dict[str, Any]
    parameter_sensitivity: Dict[str, float]  # param_name -> variation std dev / mean
    is_stable: bool  # True if small parameter changes don't cause massive score drops
    stability_score: float  # 0.0 to 1.0
    recommendations: List[str] = Field(default_factory=list)


class MonteCarloResult(BaseModel):
    method: str  # trade_shuffling, bootstrap, noise_injection
    n_simulations: int
    confidence_level: float
    original_return_pct: float
    original_sharpe: float
    original_max_dd_pct: float
    return_ci_lower: float
    return_ci_upper: float
    return_median: float
    max_dd_ci_upper: float  # 95% worst max drawdown
    sharpe_ci_lower: float
    sharpe_ci_upper: float
    p_value: float  # probability that random simulation beats original strategy
    is_statistically_significant: bool  # p_value < 0.05

    @property
    def max_drawdown_ci_upper(self) -> float:
        return self.max_dd_ci_upper

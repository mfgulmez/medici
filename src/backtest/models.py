import os
import typing
from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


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
    initial_holdings: dict[str, Decimal] = Field(default_factory=dict)

    # Risk-free rate — single source of truth (annual, e.g. 0.425 = 42.5%)
    risk_free_rate: float = Field(default_factory=get_default_risk_free_rate)

    # Benchmark funds to compare against
    benchmark_tickers: list[str] = Field(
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

    # Cash Yield / PPF Accrual integration (Defaults to False for pure alpha evaluation, ADR 0010)
    accrue_cash_yield: bool = False
    cash_yield_annual_rate: float = Field(default_factory=get_default_cash_yield_rate)

    # Inflation rate for Real Return calculations (e.g. 0.50 = 50% annual inflation)
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)
    use_dynamic_inflation: bool = True

    # Rolling calculation window in trading days (~3 months = 63)
    rolling_window: int = 63

    # Strategy parameter overrides (optional, e.g. derived from optimization studies)
    rsi_oversold: int | None = None
    dip_buy_atr_multiplier: float | None = None
    profit_take_atr_multiplier: float | None = None
    enable_trend_filter: bool = True
    sma_short: int | None = 50
    sma_long: int | None = 200
    profit_take_ratio: float | None = 0.50
    enable_trailing_stop: bool = True
    trailing_stop_atr_multiplier: float | None = 2.5
    cooldown_days: int | None = 3
    min_holding_bars: int | None = 2
    source_optimization_id: str | None = None

    # Dynamic universe screening & periodic rotation
    enable_universe_rotation: bool = False
    rotation_frequency: str = "monthly"  # "monthly" | "quarterly"
    rotation_metric: str = "sharpe"  # "sharpe" | "momentum" | "inverse_vol"
    rotation_top_k: int = 5
    candidate_pool: list[str] = Field(default_factory=list)

    @field_validator(
        "risk_free_rate",
        "cash_yield_annual_rate",
        "inflation_annual_rate",
        mode="before",
    )
    @classmethod
    def validate_rates(cls: typing.Any, v: typing.Any) -> typing.Any:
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
    settlement_date: str | None = None
    pnl: Decimal | None = None
    pnl_pct: Decimal | None = None


class DailySnapshot(BaseModel):
    date: str
    total_value: Decimal
    cash: Decimal
    pending_cash: Decimal = Decimal("0")  # Unsettled proceeds
    holdings: dict[str, Decimal]  # asset_code -> quantity
    active_signals: int
    regime: str | None = None  # BULL/NEUTRAL/BEAR


class BacktestResult(BaseModel):
    config: BacktestConfig
    final_value: Decimal
    total_return_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    daily_snapshots: list[DailySnapshot]
    total_trades_executed: int
    error_log: list[str] = Field(default_factory=list)
    dataset_hash: str | None = None
    engine_version: str = "1.0.0"

    # Real Returns (Inflation adjusted)
    real_total_return_pct: float | None = None
    real_cagr: float | None = None
    cagr: float | None = None

    # Extended metrics (populated by PerformanceMetrics)
    sortino_ratio: float | None = None
    calmar_ratio: float | None = None
    alpha: float | None = None
    beta: float | None = None
    r_squared: float | None = None
    information_ratio: float | None = None
    tracking_error: float | None = None
    var_95: float | None = None
    cvar_95: float | None = None
    omega_ratio: float | None = None
    profit_factor: float | None = None
    win_rate: float | None = None
    expectancy: float | None = None
    max_consecutive_wins: int | None = None
    max_consecutive_losses: int | None = None
    max_drawdown_duration_days: int | None = None
    max_drawdown_recovery_days: int | None = None

    # Benchmark comparison metrics (per benchmark)
    benchmark_metrics: dict[str, dict[str, float]] = Field(default_factory=dict)
    benchmark_curves: dict[str, list[float]] = Field(default_factory=dict)

    # Trade details
    trade_log: list[TradeRecord] = Field(default_factory=list)

    # Performance Attribution Decomposition (Ticket 04 / ADR 0010)
    pure_trading_return_pct: float | None = None
    cash_yield_return_pct: float | None = None
    pure_trading_sharpe: float | None = None
    total_stopaj_paid: Decimal = Decimal("0")
    total_commissions_paid: Decimal = Decimal("0")
    tax_drag_pct: float = 0.0
    pure_trading_nav_series: list[float] = Field(default_factory=list)
    total_swept_nav_series: list[float] = Field(default_factory=list)

    # Time-series rolling metrics & advanced analytics (Faz 2)
    rolling_sharpe: list[float] = Field(default_factory=list)
    rolling_drawdown: list[float] = Field(default_factory=list)
    rolling_beta: list[float] = Field(default_factory=list)
    monthly_returns: dict[int, dict[int, float | None]] = Field(default_factory=dict)
    return_distribution: dict[str, float] = Field(default_factory=dict)
    trade_summary: dict[str, Any] = Field(default_factory=dict)


class WalkForwardWindow(BaseModel):
    window_id: int
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    best_params: dict[str, Any]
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
    windows: list[WalkForwardWindow]
    total_oos_return_pct: float
    avg_is_return_pct: float
    avg_oos_return_pct: float
    wfe: float  # Walk-Forward Efficiency = avg_oos / avg_is
    is_robust: bool  # wfe > 0.5 and total_oos_return_pct > 0
    combined_oos_snapshots: list[DailySnapshot] = Field(default_factory=list)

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
    best_params: dict[str, Any]
    best_score: float
    objective: (
        str  # sharpe, sortino, calmar, return, pure_alpha, real_return, real_cagr
    )
    method: str  # grid, walk_forward, random_search, hrp, bayesian
    total_combinations_tested: int
    execution_time_seconds: float
    all_results: list[dict[str, Any]] = Field(default_factory=list)
    walk_forward_result: WalkForwardResult | None = None
    stability_score: float | None = None
    p_value: float | None = None
    is_statistically_significant: bool | None = None
    top_candidates: list[dict[str, Any]] = Field(default_factory=list)
    optimal_weights: dict[str, float] | None = None
    deflated_sharpe_ratio: float | None = None
    dsr_p_value: float | None = None
    plateau_breadth: float | None = None
    cliff_risk: float | None = None


class StabilityReport(BaseModel):
    best_params: dict[str, Any]
    parameter_sensitivity: dict[str, float]  # param_name -> variation std dev / mean
    is_stable: bool  # True if small parameter changes don't cause massive score drops
    stability_score: float  # 0.0 to 1.0
    recommendations: list[str] = Field(default_factory=list)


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


class BacktestRequest(BaseModel):
    start_date: str
    end_date: str
    initial_capital: float = 100000.0
    use_kelly: bool = True
    use_atr: bool = True
    funds_to_trade: list[str]
    run_walk_forward: bool = False
    wf_preset: str = "turkey_standard"
    run_monte_carlo: bool = False
    mc_simulations: int = 500
    accrue_cash_yield: bool = True
    cash_yield_rate: float | None = None
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)
    use_dynamic_inflation: bool = True
    risk_free_rate: float | None = None
    rsi_oversold: int | None = None
    dip_buy_atr_multiplier: float | None = None
    profit_take_atr_multiplier: float | None = None
    enable_trend_filter: bool = True
    sma_short: int | None = None
    sma_long: int | None = None
    profit_take_ratio: float | None = None
    enable_trailing_stop: bool = True
    trailing_stop_atr_multiplier: float | None = None
    cooldown_days: int | None = None
    min_holding_bars: int | None = None
    source_optimization_id: str | None = None
    label: str | None = None
    enable_universe_rotation: bool = False
    rotation_frequency: str = "monthly"
    rotation_metric: str = "sharpe"
    rotation_top_k: int = 5
    candidate_pool: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_dates(self) -> typing.Any:
        from datetime import datetime

        try:
            start = datetime.strptime(self.start_date, "%Y-%m-%d").date()
            end = datetime.strptime(self.end_date, "%Y-%m-%d").date()
            if start >= end:
                raise ValueError("start_date must be before end_date")
        except ValueError as e:
            raise ValueError(f"Invalid date formats or range: {e}")
        return self

    @model_validator(mode="after")
    def validate_sma_periods(self) -> "BacktestRequest":
        if (
            self.enable_trend_filter
            and self.sma_short is not None
            and self.sma_long is not None
        ):
            if self.sma_short >= self.sma_long:
                raise ValueError(
                    f"sma_short ({self.sma_short}) must be strictly less than sma_long ({self.sma_long})"
                )
        return self

    @field_validator("sma_short", "sma_long", mode="before")
    @classmethod
    def coerce_int_sma(cls, v: typing.Any) -> int | None:
        if v is None or v == "":
            return None
        try:
            return int(round(float(v)))
        except (ValueError, TypeError):
            return None

    @field_validator("cash_yield_rate", mode="before")
    @classmethod
    def normalize_cash_yield(cls, v: typing.Any) -> typing.Any:
        if v is None or v == "":
            return None
        try:
            val = float(v)
            import numpy as np

            if np.isnan(val):
                return None
            return val / 100.0 if val > 1.0 else val
        except (ValueError, TypeError):
            return None

    @field_validator("inflation_annual_rate", mode="before")
    @classmethod
    def normalize_inflation(cls, v: typing.Any) -> typing.Any:
        if v is None or v == "":
            return get_default_inflation_rate()
        try:
            val = float(v)
            import numpy as np

            if np.isnan(val):
                return get_default_inflation_rate()
            return val / 100.0 if val > 1.0 else val
        except (ValueError, TypeError):
            return get_default_inflation_rate()

    @field_validator("risk_free_rate", mode="before")
    @classmethod
    def normalize_risk_free_rate(cls, v: typing.Any) -> typing.Any:
        if v is None or v == "":
            return None
        try:
            val = float(v)
            import numpy as np

            if np.isnan(val):
                return None
            return val / 100.0 if val > 1.0 else val
        except (ValueError, TypeError):
            return None


class OptimizationRequest(BaseModel):
    funds_to_trade: list[str]
    start_date: Any
    end_date: Any
    initial_capital: float = 100000.0
    optimization_type: str = (
        "portfolio_weights"  # "portfolio_weights" | "strategy_params" | "joint"
    )
    method: str = "hrp"  # "hrp" | "random_search" | "grid"
    objective: str = "sharpe"
    max_evals: int = 30
    max_asset_weight: float = 0.25
    optimal_weights: dict[str, float] | None = None


class OptimizeRequest(BaseModel):
    start_date: str
    end_date: str
    initial_capital: float = 100000.0
    funds_to_trade: list[str]
    optimization_type: str = "strategy_params"
    method: str = "random_search"
    objective: str = "sharpe"
    max_evals: int = 30
    top_n: int = 5
    max_asset_weight: float = 0.25
    rsi_oversold_range: list[int] = [20, 25, 30, 35]
    dip_buy_atr_range: list[float] = [1.5, 2.0, 2.5, 3.0]
    profit_take_atr_range: list[float] = [2.5, 3.0, 3.5, 4.0]
    sma_short_range: list[int] = [20, 50, 100]
    sma_long_range: list[int] = [100, 150, 200]
    profit_take_ratio_range: list[float] = [0.25, 0.50, 0.75, 1.0]
    cooldown_days_range: list[int] = [1, 3, 5, 10]
    trailing_stop_atr_range: list[float] = [1.5, 2.0, 2.5, 3.0]
    accrue_cash_yield: bool = True
    cash_yield_rate: float | None = None
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)
    use_dynamic_inflation: bool = True
    risk_free_rate: float | None = None
    label: str | None = None

    @model_validator(mode="after")
    def check_dates(self) -> typing.Any:
        from datetime import datetime

        try:
            start = datetime.strptime(self.start_date, "%Y-%m-%d").date()
            end = datetime.strptime(self.end_date, "%Y-%m-%d").date()
            if start >= end:
                raise ValueError("start_date must be before end_date")
        except ValueError as e:
            raise ValueError(f"Invalid date formats or range: {e}")
        return self

    @field_validator("cash_yield_rate", mode="before")
    @classmethod
    def normalize_cash_yield(cls, v: typing.Any) -> typing.Any:
        if v is None or v == "":
            return None
        try:
            val = float(v)
            import numpy as np

            if np.isnan(val):
                return None
            return val / 100.0 if val > 1.0 else val
        except (ValueError, TypeError):
            return None

    @field_validator("inflation_annual_rate", mode="before")
    @classmethod
    def normalize_inflation(cls, v: typing.Any) -> typing.Any:
        if v is None or v == "":
            return get_default_inflation_rate()
        try:
            val = float(v)
            import numpy as np

            if np.isnan(val):
                return get_default_inflation_rate()
            return val / 100.0 if val > 1.0 else val
        except (ValueError, TypeError):
            return get_default_inflation_rate()

    @field_validator("risk_free_rate", mode="before")
    @classmethod
    def normalize_risk_free_rate(cls, v: typing.Any) -> typing.Any:
        if v is None or v == "":
            return None
        try:
            val = float(v)
            import numpy as np

            if np.isnan(val):
                return None
            return val / 100.0 if val > 1.0 else val
        except (ValueError, TypeError):
            return None

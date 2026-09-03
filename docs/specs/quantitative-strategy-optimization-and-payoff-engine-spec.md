# Engineering Specification: Quantitative Strategy Optimization, Trend-Gated Alpha & Payoff Asymmetry Engine

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Related PRD:** [PRD-2026-005: Quantitative Strategy Optimization, Trend-Gated Alpha, and Payoff Asymmetry Engine](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/quantitative-strategy-optimization-and-payoff-engine-prd.md)  
**Related ADRs:** [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md), [ADR 0010](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0010-cash-overlay-attribution-and-dynamic-sweep-indexing.md), [ADR 0012](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0012-dynamic-universe-selection-and-portfolio-weight-optimization.md), [ADR 0013](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0013-point-in-time-signal-lifecycle-and-execution-parity.md)  
**Date:** 2026-08-22  

---

## 1. Technical Problem Statement

Medici's backtest engine, signal rules, and strategy optimizer exhibit mathematical and structural limitations during pure trading alpha evaluation (`accrue_cash_yield: false`):

1. **Rigid Profit-Taking & Payoff Truncation:**
   * [`StrategyRules`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/rules.py) supports only full position exits when price hits `profit_take_atr_multiplier`. In strong multi-month uptrends (e.g. `FROTO`, `BIMAS`), positions are closed at minor $+3\%$ to $+5\%$ gains, truncating the fat right-tail. In contrast, losing positions drift to stop-loss levels, creating a compressed **Profit Factor of 1.08** despite a **68.74% win rate**.
2. **Missing Macro Trend-Gating:**
   * `dip_buy_atr_multiplier` and `rsi_oversold` evaluate mean-reversion in isolation without evaluating whether the asset is above or below its long-term moving average ($\text{SMA}_{200}$). In multi-year structural laggards (`HEKTS`, `GUBRF`, `SASA`, `SISE`), the engine repeatedly buys falling knives, generating **-11,159 TL in cumulative losses**.
3. **Execution Churn & Excessive Commission Drag:**
   * Rapid buy-sell cycling without a mandatory post-exit cooldown window generated **909 trades paying 2,339.41 TL in commissions**, consuming **44.4% of gross trading profit**.
4. **Constrained Optimizer Search Bounds & Metric Selection:**
   * [`StrategyOptimizer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py) only exposes `rsi_oversold`, `dip_buy_atr_multiplier`, and `profit_take_atr_multiplier`. Trend filters and partial scaling parameters cannot be optimized. Furthermore, when cash sweep is disabled, the optimizer lacks native objective scoring for **Sortino Ratio** (downside semi-deviation), **Calmar Ratio** ($\text{CAGR} / \text{MaxDD}$), and **Profit Factor**.
5. **Silent Pre-Flight Cache Failures:**
   * [`HistoricalDataLoader`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/data_loader.py) returns `None` for un-cached tickers without aborting or flagging data gaps. In the latest run, `KOZAL` had 0 rows in `historical_prices.db` and was silently skipped during the 500-second optimization run.

---

## 2. Proposed Architecture Changes

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              MEDICI ARCHITECTURE OVERVIEW                              │
├──────────────────────────────────┬─────────────────────────────────────────────────────┤
│ src/signals/rules.py             │ Trend filters, partial exit ratios, cooldown days   │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/signals/technical.py         │ Vectorized SMA200/50 & ATR Trailing Stop calculations│
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/engine.py           │ Partial lot execution, trailing stop tracking,      │
│                                  │ and post-trade cooldown state management            │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/optimizer.py        │ Expanded parameter spaces, Bayesian Optuna search,  │
│                                  │ Sortino/Calmar/ProfitFactor objective functions     │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/data_loader.py      │ PreFlightValidator & Cache Integrity Analyzer       │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/dashboard/routes/backtest.py │ API schema expansion for trend & exit overrides     │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/dashboard-client/            │ React UI controls for trend-gating & new objectives │
└──────────────────────────────────┴─────────────────────────────────────────────────────┘
```

---

## 3. Interface Definitions & Data Models

### 3.1. Strategy Rules & Parameter Overrides Schema

In `src/signals/rules.py` and `src/core/models.py`:

```python
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator


class StrategyRules(BaseModel):
    """Parameter rules governing signal generation, trend filtering, and risk exits."""

    # 1. Macro Trend Filter
    enable_trend_filter: bool = Field(
        default=True,
        description="When True, long dip-buy entries require Price > SMA(sma_long).",
    )
    sma_short: int = Field(
        default=50, ge=5, le=100, description="Short-term trend SMA period."
    )
    sma_long: int = Field(
        default=200, ge=20, le=300, description="Macro regime SMA period."
    )

    # 2. Entry Indicators
    rsi_period: int = Field(default=14, ge=2, le=50)
    rsi_oversold: int = Field(default=25, ge=5, le=50)
    rsi_overbought: int = Field(default=75, ge=50, le=95)
    atr_period: int = Field(default=14, ge=3, le=50)
    dip_buy_atr_multiplier: float = Field(default=2.0, ge=0.5, le=5.0)

    # 3. Convex Exit & Trailing Stops
    profit_take_atr_multiplier: float = Field(default=3.0, ge=1.0, le=10.0)
    profit_take_ratio: float = Field(
        default=0.50,
        ge=0.10,
        le=1.0,
        description="Fraction of holding to liquidate at initial profit target (1.0 = full exit).",
    )
    enable_trailing_stop: bool = Field(
        default=True,
        description="Enable dynamic ATR trailing stop on residual runner lots.",
    )
    trailing_stop_atr_multiplier: float = Field(default=2.5, ge=1.0, le=6.0)

    # 4. Turnover & Churn Mitigation
    cooldown_days: int = Field(
        default=3,
        ge=0,
        le=30,
        description="Mandatory lockout calendar days before re-entering the same asset.",
    )
    min_holding_bars: int = Field(default=2, ge=0, le=20)

    def get_tunable_params(self) -> dict[str, Any]:
        """Returns dictionary of all optimizable parameter names and current values."""
        return {
            "enable_trend_filter": self.enable_trend_filter,
            "sma_short": self.sma_short,
            "sma_long": self.sma_long,
            "rsi_oversold": self.rsi_oversold,
            "rsi_overbought": self.rsi_overbought,
            "rsi_period": self.rsi_period,
            "atr_period": self.atr_period,
            "dip_buy_atr_multiplier": self.dip_buy_atr_multiplier,
            "profit_take_atr_multiplier": self.profit_take_atr_multiplier,
            "profit_take_ratio": self.profit_take_ratio,
            "enable_trailing_stop": self.enable_trailing_stop,
            "trailing_stop_atr_multiplier": self.trailing_stop_atr_multiplier,
            "cooldown_days": self.cooldown_days,
            "min_holding_bars": self.min_holding_bars,
        }
```

---

### 3.2. Signal Engine Vectorized Trend & Exit Evaluation

In `src/signals/engine.py` and `src/signals/technical.py`:

```python
class SignalEngine:
    ...

    def evaluate_asset(
        self,
        symbol: str,
        price_history: list[Decimal],
        as_of_date: date,
        current_position: int = 0,
        cost_basis: Decimal = Decimal("0"),
        peak_price: Decimal = Decimal("0"),
        last_exit_date: date | None = None,
    ) -> list[Signal]:
        """
        Evaluates signals enforcing trend filters, ATR dip thresholds,
        partial profit targets, and trailing stops.
        """
        signals = []
        prices = np.array([float(p) for p in price_history])
        if len(prices) < max(self.rules.sma_long, self.rules.rsi_period + 1):
            return signals

        curr_p = prices[-1]

        # 1. Cooldown Enforcement
        if (
            last_exit_date is not None
            and (as_of_date - last_exit_date).days < self.rules.cooldown_days
        ):
            return signals

        # 2. Trend Calculation
        sma_long_val = np.mean(prices[-self.rules.sma_long :])
        sma_short_val = np.mean(prices[-self.rules.sma_short :])
        trend_bullish = (
            curr_p >= sma_long_val if self.rules.enable_trend_filter else True
        )

        # 3. Mean Reversion Entry
        if current_position == 0 and trend_bullish:
            ema20 = float(TechnicalIndicators.ema(prices, period=20)[-1])
            atr_val = float(
                TechnicalIndicators.atr(prices, period=self.rules.atr_period)[-1]
            )
            rsi_val = float(
                TechnicalIndicators.rsi(prices, period=self.rules.rsi_period)[-1]
            )

            dip_barrier = ema20 - (self.rules.dip_buy_atr_multiplier * atr_val)
            if curr_p <= dip_barrier and rsi_val <= self.rules.rsi_oversold:
                signals.append(
                    Signal(
                        asset_code=symbol,
                        signal_type=SignalType.BUY,
                        strength=Decimal(
                            str(
                                round(
                                    min(
                                        1.0,
                                        (self.rules.rsi_oversold - rsi_val) / 20.0
                                        + 0.5,
                                    ),
                                    2,
                                )
                            )
                        ),
                        source="DIP_BUY_TREND_GATED",
                        date=as_of_date,
                    )
                )

        # 4. Exit / Partial Scaling Evaluation
        elif current_position > 0:
            cost_b = float(cost_basis)
            pk_p = max(float(peak_price), curr_p)
            atr_val = float(
                TechnicalIndicators.atr(prices, period=self.rules.atr_period)[-1]
            )

            # Profit Target Scaling (Partial or Full)
            pt_target = cost_b + (self.rules.profit_take_atr_multiplier * atr_val)
            if curr_p >= pt_target:
                signals.append(
                    Signal(
                        asset_code=symbol,
                        signal_type=SignalType.SELL_PARTIAL
                        if self.rules.profit_take_ratio < 1.0
                        else SignalType.SELL,
                        quantity_ratio=Decimal(str(self.rules.profit_take_ratio)),
                        source="PROFIT_TAKE_ATR",
                        date=as_of_date,
                    )
                )

            # Trailing Stop on Residual Lots
            elif self.rules.enable_trailing_stop and pk_p > cost_b:
                trail_barrier = pk_p - (
                    self.rules.trailing_stop_atr_multiplier * atr_val
                )
                if curr_p <= trail_barrier:
                    signals.append(
                        Signal(
                            asset_code=symbol,
                            signal_type=SignalType.SELL,
                            quantity_ratio=Decimal("1.0"),
                            source="TRAILING_STOP_ATR",
                            date=as_of_date,
                        )
                    )

        return signals
```

---

### 3.3. Multi-Objective Function Scoring in StrategyOptimizer

In `src/backtest/optimizer.py`:

```python
class StrategyOptimizer:
    ...

    def _get_objective_score(self, res: BacktestResult, objective: str) -> float:
        """Computes standardized objective score for optimization trials."""
        if res is None:
            return -999.0

        if objective == "sharpe":
            return float(res.sharpe_ratio)
        elif objective == "sortino":
            return float(res.sortino_ratio) if res.sortino_ratio is not None else -999.0
        elif objective == "calmar":
            return float(res.calmar_ratio) if res.calmar_ratio is not None else -999.0
        elif objective == "profit_factor":
            return float(res.profit_factor) if res.profit_factor is not None else 0.0
        elif objective == "pure_alpha":
            return (
                float(res.pure_trading_return_pct)
                if res.pure_trading_return_pct is not None
                else float(res.total_return_pct)
            )
        elif objective == "return":
            return float(res.total_return_pct)
        else:
            return float(res.sharpe_ratio)
```

---

### 3.4. Pre-Flight Universe Cache Validator

In `src/backtest/data_loader.py`:

```python
@dataclass
class PreFlightReport:
    is_valid: bool
    total_assets_requested: int
    valid_assets_count: int
    missing_assets: list[str]
    coverage_details: dict[str, dict[str, Any]]
    error_message: str | None = None


class PreFlightValidator:
    """Ensures historical market data completeness prior to backtest / optimization execution."""

    @staticmethod
    def validate_cache(
        data_loader: HistoricalDataLoader,
        assets: list[str],
        start_date: date,
        end_date: date,
        min_required_bars: int = 100,
    ) -> PreFlightReport:
        missing = []
        coverage = {}

        for sym in assets:
            bars = data_loader.get_price_series(sym, start_date, end_date)
            count = len(bars) if bars else 0
            coverage[sym] = {
                "bar_count": count,
                "is_sufficient": count >= min_required_bars,
            }
            if count < min_required_bars:
                missing.append(sym)

        is_valid = len(missing) == 0
        error_msg = (
            f"Pre-flight cache check failed: {len(missing)} assets have insufficient data: {missing}. "
            "Please sync historical prices before running optimization."
            if not is_valid
            else None
        )

        return PreFlightReport(
            is_valid=is_valid,
            total_assets_requested=len(assets),
            valid_assets_count=len(assets) - len(missing),
            missing_assets=missing,
            coverage_details=coverage,
            error_message=error_msg,
        )
```

---

## 4. Test Seams & Acceptance Verification

### 4.1. Unit Tests (`tests/unit/`)
1. `tests/unit/test_trend_gated_signals.py`:
   * Feeds artificial downtrend price series ($\text{Price} < \text{SMA}_{200}$) with RSI $< 20$ and ATR dip $< -3.0$. Asserts **zero BUY signals emitted**.
   * Feeds uptrend price series ($\text{Price} > \text{SMA}_{200}$) with matching dip parameters. Asserts **valid BUY signal emitted**.
2. `tests/unit/test_partial_profit_and_trailing_stop.py`:
   * Buys 100 shares of `BIMAS` at 100 TL.
   * Simulates price rising to $+3\times\text{ATR}$ (115 TL). Verifies `SELL_PARTIAL` order fills 50 shares and retains 50 shares in `holdings`.
   * Simulates subsequent price drop from peak (125 TL $\rightarrow$ 112 TL). Verifies ATR Trailing Stop triggers liquidation of residual 50 shares.
3. `tests/unit/test_trade_cooldown.py`:
   * Executes a sell order on date $T$. Verifies that subsequent dip-buy signals for the same asset on dates $T+1$ and $T+2$ are suppressed when `cooldown_days = 3`.
4. `tests/unit/test_preflight_validator.py`:
   * Tests validator against mock database missing `KOZAL`. Asserts `is_valid == False` with explicit message listing `KOZAL`.

### 4.2. Integration Tests (`tests/integration/`)
1. `tests/integration/test_bayesian_optimizer_expanded.py`:
   * Runs Optuna Bayesian optimization across 20 trials tuning `[sma_short, sma_long, dip_buy_atr_multiplier, profit_take_atr_multiplier, profit_take_ratio]` against `objective="sortino"`.
   * Asserts optimization finishes with valid `best_params`, positive `top_candidates` array, and finite Sortino score.
2. `tests/integration/test_backtest_route_validation.py`:
   * Posts a backtest request with missing asset to `/api/backtest/run`. Verifies HTTP 422 / 400 error containing pre-flight diagnostics.

---

## 5. Database Schema & Migration Plan

The changes are backward-compatible and rely on existing SQLite tables (`historical_prices.db`, `medici.db`). No destructive migrations are required.

To record optimization study provenance and expanded parameter sets, update `optimizer_results` JSON metadata storage:

```json
{
  "best_params": {
    "enable_trend_filter": true,
    "sma_short": 50,
    "sma_long": 200,
    "rsi_oversold": 25,
    "dip_buy_atr_multiplier": 2.0,
    "profit_take_atr_multiplier": 3.0,
    "profit_take_ratio": 0.50,
    "enable_trailing_stop": true,
    "trailing_stop_atr_multiplier": 2.5,
    "cooldown_days": 3
  },
  "objective": "sortino",
  "method": "bayesian"
}
```

---

## 6. Dependency & Stack Analysis

* **`optuna`**: Used for Tree-structured Parzen Estimator (TPE) Bayesian hyperparameter search.
* **`numpy` & `scipy`**: Vectorized rolling moving averages, ATR calculations, and Sortino/Calmar down-side deviation formulas.
* **`pydantic` v2**: Input validation, parameter bounds checking, and API serialization.
* **Medici Guardrails Compliance**:
  * Strict Decimal execution in [`MockOEMS`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/engine.py).
  * Strict integer share lot quantization (`math.floor`).
  * 100% Type-safe with `mypy --strict` compliance.

---

## 7. Implementation Breakdown

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ IMPLEMENTATION TASKS                                                                   │
├─────────┬──────────────────────────────────────────────────────────────────────────────┤
│ Ticket 1│ Signal Engine: Trend Filter & StrategyRules Pydantic Model Expansion         │
│ Ticket 2│ OEMS & Simulator: Partial Lot Scaling (profit_take_ratio) & Trailing Stop   │
│ Ticket 3│ Backtest Engine: Trade Cooldown & Post-Exit Lockout State Management         │
│ Ticket 4│ PreFlightValidator: Cache Coverage & Incomplete Data Diagnostic Check       │
│ Ticket 5│ StrategyOptimizer: Multi-Objective Scoring (Sortino/Calmar/ProfitFactor/Alpha│
│ Ticket 6│ Bayesian Search Space Expansion (Optuna TPE Sampler with Expanded Rules)     │
│ Ticket 7│ Dashboard UI: Form Controls for Trend Filter, Cooldown, and Objective Options│
└─────────┴──────────────────────────────────────────────────────────────────────────────┘
```

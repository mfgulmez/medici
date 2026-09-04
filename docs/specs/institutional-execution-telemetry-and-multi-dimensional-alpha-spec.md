# Engineering Specification: Institutional Execution Telemetry, Order Provenance, and Multi-Dimensional Alpha Suite

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Related ADRs:**
- [ADR 0020: Point-in-Time Model Auditability and Parameter Provenance](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0020-point-in-time-model-auditability-and-parameter-provenance.md)
- [ADR 0022: Execution Telemetry Harness, Real Shadow Mark-to-Market Valuation, and Model Degradation Telemetry](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0022-execution-telemetry-harness-and-shadow-parity.md)
- [ADR 0023: Order Provenance Lineage, Parent-Child Hierarchy, and Internal Netting Attribution](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0023-order-provenance-and-netting-attribution.md)
- [ADR 0024: Multi-Dimensional Alpha, Volume-Flow Gating, and Sector-Neutral Fundamental Factor Scoring](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0024-multi-dimensional-alpha-and-factor-scoring.md)
- [ADR 0025: Stationary Block Bootstrap, Directional Movement Integrity, and High-Water-Mark Trailing Stops](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0025-statistical-rigor-and-mathematical-integrity.md)  
**Related Specs:**
- [taxonomy-adaptive-presets-and-institutional-risk-governance-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/taxonomy-adaptive-presets-and-institutional-risk-governance-spec.md)
- [production-strategy-hydration-and-model-provenance-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/production-strategy-hydration-and-model-provenance-spec.md)
- [production-strategy-orchestration-and-shadow-execution-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/production-strategy-orchestration-and-shadow-execution-spec.md)  
**Date:** 2026-09-04  

---

## 1. Technical Problem Statement

Following the exhaustive quantitative audit in `analysis_results.md` and subsequent Socratic stress-testing across institutional benchmarks (**Federal Reserve SR 11-7**, **SEC Rule 15c3-5**, **MiFID II RTS 25**, and **AQR Multi-Factor Equity Standards**), two primary structural deficiencies must be engineered out of Medici:

1. **Synthetic Telemetry and Broken Production Plumbing (Domain B):**
   - `ShadowTradingService.run_shadow_cycle()` evaluates canary strategy performance via hardcoded constants (`daily_ret = 0.001`, `te = 0.002`) rather than calculating real mark-to-market position valuations against market closing bars.
   - `ModelDegradationCircuitBreaker.evaluate_profile_health()` receives empty return vectors (`live_returns=[]`, `backtest_returns=[]`), completely disabling SR 11-7 model degradation protection in live routes.
   - Neither shadow cycles nor degradation checks are registered in `MediciScheduler` (`scheduler.py`) or the ARQ background worker (`src/worker.py`), leaving governance features as orphaned manual endpoints.
   - The `Order` entity lacks `signal_id`, `strategy_profile_id`, `parameter_hash`, and `parent_order_ids`. When `OrderNettingBasket` combines tactical alpha with rebalance drift orders, MiFID II provenance collapses into unstructured text strings.

2. **Single-Dimension Alpha & Mathematical Approximations (Domain A):**
   - The signal engine is restricted to price/time technical indicators. Volume data is used for slippage in `simulator.py` but is completely absent from signal generation (zero volume indicators in `TechnicalIndicators`), causing severe whipsaw losses on low-volume false breakouts.
   - Fundamental valuation ratios (P/E, P/B) are scraped by `ISBankFetcher` but disconnected from signal generation.
   - `MonteCarloValidator.bootstrap_returns()` assumes Independent and Identically Distributed (IID) daily returns, destroying volatility clustering and underestimating tail drawdown risk.
   - `TechnicalIndicators.adx()` computes $+DI/-DI$ from close prices rather than Welles Wilder's true directional movement ($+DM/-DM$).
   - `TrailingStopLossRule` anchors stop prices to initial `cost_basis` instead of `peak_price`, causing winning runner positions to round-trip into drawdowns.

---

## 2. Proposed Architecture Changes

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   MEDICI INSTITUTIONAL QUANT ENGINEERING UPGRADE                                 │
├──────────────────────────────────┬───────────────────────────────────────────────────────────────────────────────┤
│ src/core/models.py               │ + OrderOrigin enum (TACTICAL_ALPHA, MODEL_REBALANCE, NET_CONSOLIDATED, etc.) │
│                                  │ + Order fields: origin, signal_id, strategy_profile_id, parameter_hash,       │
│                                  │   parent_order_ids. StrategyProfile: baseline_daily_returns field.             │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/services/shadow.py           │ + Real Mark-to-Market Shadow Valuation Engine:                                │
│                                  │   - Uses new SQLite table `shadow_holdings` for explicit virtual positions    │
│                                  │   - Calculates NAV_t = Cash_t + sum(Qty * ClosePrice_t)                        │
│                                  │   - Computes daily percentage returns and real tracking error vs backtest     │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/services/strategies.py       │ + ModelDegradationCircuitBreaker real return alignment:                       │
│                                  │   - Queries live portfolio daily returns from PortfolioTracker                │
│                                  │   - Reads baseline_daily_returns from StrategyProfile                          │
│                                  │   - Auto-demotes to ARCHIVED and purges tactical signals upon breach          │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ scheduler.py & src/worker.py     │ + EOD Cron Registration:                                                      │
│                                  │   - 18:40 TRT: run_shadow_cycle (post-price cache)                            │
│                                  │   - 18:45 TRT: evaluate_model_degradation (prior to daily report)             │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/execution/order_netting.py   │ + Pro-Rata Attribution and Parent-Child Order Tracking:                       │
│                                  │   - Stamped net orders carry parent_order_ids                                 │
│                                  │   - Internal crossing volume Q_cross executed at zero slippage/commission     │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/signals/indicators.py        │ + Volume Indicator Suite: vwap(), obv(), mfi()                                │
│                                  │ + Welles Wilder Directional Movement: true adx(prices, highs, lows)           │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/signals/rules/               │ + VolumeConfirmationGate embedded in trend/breakout rules                     │
│                                  │ + MoneyFlowRule (MFI oversold + OBV accumulation)                             │
│                                  │ + FundamentalValueRule (Sector-neutral Modified Z-Score on E/P and B/P)       │
│                                  │ + TrailingStopLossRule: Monotonic Ratchet Invariance from peak_price          │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/backtest/universe_screener.py│ + Multi-Factor Composite Screener (Momentum + LowVol + Value) with Hysteresis │
├──────────────────────────────────┼───────────────────────────────────────────────────────────────────────────────┤
│ src/backtest/monte_carlo.py      │ + Politis & Romano (1994) Stationary Block Bootstrap (geometric block length) │
└──────────────────────────────────┴───────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Mathematical Foundations & Implementation Formulations

### 3.1. Real Mark-to-Market Shadow Valuation (ADR 0022)

The virtual shadow portfolio operates with an explicit virtual cash balance $C_t$ and virtual inventory lots $Q_{i,t}$ stored in `shadow_holdings`:

$$\text{NAV}_t = C_t + \sum_{i \in \mathcal{H}_{\text{shadow}}} Q_{i,t} \cdot P_{i,t}^{\text{close}}$$

Daily shadow return $R_{\text{shadow},t}$ and tracking error $TE_t$ against historical backtest return vector $\vec{r}_{\text{backtest}}$:

$$R_{\text{shadow},t} = \frac{\text{NAV}_t - \text{NAV}_{t-1}}{\text{NAV}_{t-1}}$$

$$TE_t = \sqrt{\frac{1}{K-1} \sum_{k=1}^{K} \left(R_{\text{shadow}, t-k+1} - r_{\text{backtest}, t-k+1}\right)^2}$$

If $TE_t > 2 \cdot \sigma_{\text{backtest}}$ or average slippage exceeds $1.50\%$, `ModelDriftReport` trips `is_drift_detected = True`.

### 3.2. Pro-Rata Attribution and Internal Crossing Friction Allocation (ADR 0023)

When `OrderNettingBasket` consolidates an Alpha order $O_{\alpha} = (Q_{\alpha}, \text{action}_{\alpha})$ and a Rebalance order $O_{\text{reb}} = (Q_{\text{reb}}, \text{action}_{\text{reb}})$:

1. **Opposing Directions ($O_{\alpha} \text{ BUY}, O_{\text{reb}} \text{ SELL}$):**
   - Internal Crossing Quantity: $Q_{\text{cross}} = \min(Q_{\alpha}, Q_{\text{reb}})$.
   - Market Executed Quantity: $Q_{\text{net}} = |Q_{\alpha} - Q_{\text{reb}}|$.
   - Internal crossing executions are booked at benchmark reference price $P_{\text{ref}}$ with $\text{Slippage} = 0$ and $\text{Commission} = 0$.
   - The executed market transaction cost (slippage + fee) is assigned 100% to the net residual direction.
   - Cost savings credit: $\text{Savings} = Q_{\text{cross}} \cdot (\text{BIST Slippage} + \text{Commission Rate})$.

2. **Same Direction:**
   - Both orders execute additively; transaction costs are partitioned pro-rata:
     $$w_i = \frac{Q_i \cdot P_{\text{ref}}}{\sum Q_k \cdot P_{\text{ref}}}$$

### 3.3. Volume Indicator Mathematics (ADR 0024)

1. **Volume-Weighted Average Price (VWAP):**
   $$\text{VWAP}_t = \frac{\sum_{k=1}^{t} P_{\text{typical}, k} \cdot V_k}{\sum_{k=1}^{t} V_k}, \quad P_{\text{typical}, k} = \frac{H_k + L_k + C_k}{3}$$

2. **On-Balance Volume (OBV):**
   $$\text{OBV}_t = \text{OBV}_{t-1} + \begin{cases} V_t & \text{if } C_t > C_{t-1} \\ -V_t & \text{if } C_t < C_{t-1} \\ 0 & \text{if } C_t = C_{t-1} \end{cases}$$

3. **Money Flow Index (MFI, 14-period):**
   $$\text{Raw Money Flow}_t = P_{\text{typical}, t} \cdot V_t$$
   $$\text{Positive Flow} = \sum_{k=1}^{14} \text{RMF}_k \cdot \mathbb{I}(P_{\text{typical}, k} > P_{\text{typical}, k-1})$$
   $$\text{Negative Flow} = \sum_{k=1}^{14} \text{RMF}_k \cdot \mathbb{I}(P_{\text{typical}, k} < P_{\text{typical}, k-1})$$
   $$\text{Money Flow Ratio (MFR)} = \frac{\text{Positive Flow}}{\text{Negative Flow}}$$
   $$\text{MFI} = 100 - \frac{100}{1 + \text{MFR}}$$

### 3.4. Sector-Neutral Modified Z-Scores on Fundamental Factors (ADR 0024)

For each equity $i$ in sector peer group $\mathcal{S}$:

1. Invert ratios to avoid division-by-zero on negative earnings:
   $$E/P_i = \frac{1}{P/E_i}, \quad B/P_i = \frac{1}{P/B_i}$$

2. Compute robust sector-relative Modified Z-Score:
   $$\text{MAD}_{\mathcal{S}} = \text{median}_{j \in \mathcal{S}} \left( | X_{j} - \text{median}_{k \in \mathcal{S}}(X_k) | \right)$$
   $$Z_{i, \mathcal{S}} = \frac{0.6745 \cdot (X_i - \text{median}_{\mathcal{S}}(X))}{\text{MAD}_{\mathcal{S}}}$$

3. Winsorize $Z_{i, \mathcal{S}} \in [-3.0, +3.0]$.

### 3.5. Politis & Romano (1994) Stationary Block Bootstrap (ADR 0025)

Given daily returns series $\vec{R} = (R_1, R_2, \dots, R_N)$:

1. Expected block length $L = \max\left(5, \lfloor N^{1/3} \rfloor\right)$, transition probability $p = 1 / L$.
2. Simulation loop:
   - Select starting index $I_1 \sim \text{Uniform}(\{1, \dots, N\})$.
   - For step $k = 2, \dots, N$:
     $$I_k = \begin{cases} \text{Uniform}(\{1, \dots, N\}) & \text{with probability } p \\ (I_{k-1} \pmod N) + 1 & \text{with probability } 1 - p \end{cases}$$
3. Produces stationary pseudo-histories preserving GARCH volatility clustering and tail fatness.

---

## 4. Interface Definitions

### 4.1. Extended Core Data Models (`src/core/models.py`)

```python
class OrderOrigin(str, Enum):
    TACTICAL_ALPHA = "TACTICAL_ALPHA"
    MODEL_REBALANCE = "MODEL_REBALANCE"
    CIRCUIT_BREAKER_EXIT = "CIRCUIT_BREAKER_EXIT"
    EMERGENCY_STOP = "EMERGENCY_STOP"
    NET_CONSOLIDATED = "NET_CONSOLIDATED"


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
    # Institutional Provenance & Netting Hierarchy (ADR 0023)
    origin: OrderOrigin = OrderOrigin.TACTICAL_ALPHA
    signal_id: str | None = None
    strategy_profile_id: str | None = None
    parameter_hash: str = ""
    parent_order_ids: list[str] = field(default_factory=list)


@dataclass
class StrategyProfile:
    id: str
    name: str
    taxonomy: AssetTaxonomy
    status: StrategyProfileStatus
    params: dict[str, Any]
    source_study_id: str | None = None
    dsr_p_value: float | None = None
    wfe: float | None = None
    plateau_breadth: float | None = None
    cliff_risk: float | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    promoted_at: datetime | None = None
    promoted_by: str | None = None
    # Self-Contained Model Governance Baseline (ADR 0022)
    baseline_daily_returns: list[float] = field(default_factory=list)
```

### 4.2. Shadow Holdings Model & SQLite Schema

```python
@dataclass
class ShadowHolding:
    profile_id: str
    asset_code: str
    quantity: Decimal
    cost_basis: Decimal
    updated_at: datetime
```

**SQLite Migration (`src/persistence/adapters/sqlite_adapter.py`):**
```sql
CREATE TABLE IF NOT EXISTS shadow_holdings (
    profile_id TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    quantity NUMERIC NOT NULL,
    cost_basis NUMERIC NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, asset_code)
);

CREATE INDEX IF NOT EXISTS idx_shadow_holdings_profile 
ON shadow_holdings (profile_id);
```

### 4.3. Indicator Signatures (`src/signals/indicators.py`)

```python
class TechnicalIndicators:
    @staticmethod
    def vwap(prices: list[float], highs: list[float], lows: list[float], volumes: list[float]) -> float:
        """Computes Volume-Weighted Average Price for the session."""
        ...

    @staticmethod
    def obv(prices: list[float], volumes: list[float]) -> list[float]:
        """Computes On-Balance Volume cumulative series."""
        ...

    @staticmethod
    def mfi(prices: list[float], highs: list[float], lows: list[float], volumes: list[float], period: int = 14) -> float:
        """Computes 14-period Money Flow Index (0-100)."""
        ...

    @staticmethod
    def adx(prices: list[float], highs: list[float], lows: list[float], period: int = 14) -> dict[str, Any]:
        """
        Computes Welles Wilder Directional Movement Index.
        Requires explicit highs and lows. Raises ValidationError if missing.
        Returns: {"adx": float, "plus_di": float, "minus_di": float, "trend": str}
        """
        ...
```

### 4.4. Scheduler & Worker Cron Interface (`scheduler.py`, `src/worker.py`)

```python
# scheduler.py additions
def run_shadow_cycle(self) -> None:
    """Evaluates mark-to-market daily snapshots across all STAGED profiles."""
    ...

def evaluate_model_degradation(self) -> None:
    """Evaluates SR 11-7 degradation circuit breaker across ACTIVE profiles."""
    ...
```

---

## 5. Migration Plan & Database Schema

1. **Schema Alterations**:
   - Create `shadow_holdings` table in `SQLiteAdapter.init_db()`.
   - Add column `baseline_daily_returns TEXT` (JSON-serialized `list[float]`) to `strategy_profiles`.
   - Add columns `origin TEXT`, `signal_id TEXT`, `strategy_profile_id TEXT`, `parameter_hash TEXT`, `parent_order_ids TEXT` to orders table if persisted.

2. **Backward Compatibility Guarantee**:
   - `baseline_daily_returns` defaults to `[]` for existing rows.
   - `Order` provenance fields default to `None` / empty list / `OrderOrigin.TACTICAL_ALPHA`.
   - Existing active profiles without baseline returns continue operating; circuit breaker logs `INSUFFICIENT_BASELINE_DATA` and falls back to absolute 15% drawdown threshold.

3. **Rollback Safety**:
   - All migrations are additive (`ALTER TABLE ADD COLUMN` or `CREATE TABLE IF NOT EXISTS`).

---

## 6. Dependency Analysis

- **Internal Module Flow:**
  - `src/execution/order_netting.py` $\to$ `src/core/models.py` (OrderOrigin, Order fields)
  - `src/services/shadow.py` $\to$ `src/persistence/adapters/sqlite_adapter.py` (`shadow_holdings`)
  - `src/services/strategies.py` $\to$ `src/portfolio/tracker.py` (fetching live portfolio return series)
  - `src/signals/rules/` $\to$ `src/signals/indicators.py` (VWAP, OBV, MFI, true ADX)
  - `src/backtest/monte_carlo.py` $\to$ `numpy` (Stationary block bootstrap geometric sampling)
- **External Dependencies:**
  - Standard library (`math`, `decimal`, `uuid`, `datetime`) + `numpy`, `scipy`. No new external packages required; fully compatible with `uv`.

---

## 7. Test Seams and Acceptance Criteria

### 7.1. Unit Testing Strategy (`tests/unit/`)

- `test_order_provenance_netting_lineage.py`:
  - Verify `OrderNettingBasket.net_orders` preserves constituent IDs in `parent_order_ids`.
  - Verify internal crossing friction attribution math ($Q_{\text{cross}}$ credit).
- `test_shadow_m2m_valuation.py`:
  - Mock market close prices, execute virtual buy orders, verify `shadow_holdings` updates.
  - Verify next-day price increase increases `NAV_t` with exact mathematical precision.
  - Verify tracking error calculated against backtest return vector.
- `test_volume_indicators.py`:
  - Known-answer unit tests for VWAP, OBV, and MFI.
  - Verify `adx()` raises `ValidationError` when highs/lows are omitted, and computes exact Welles Wilder values when supplied.
- `test_trailing_stop_hwm_ratchet.py`:
  - Simulate price sequence: 100 $\to$ 120 $\to$ 115 $\to$ 130 $\to$ 110.
  - Verify stop loss threshold monotonically ratchets upward with peak (120, 130) and never regresses downwards.
- `test_stationary_block_bootstrap.py`:
  - Run 1,000 bootstrap resamples on autocorrelated return series; verify mean and variance are preserved while volatility clustering remains intact.

### 7.2. Integration Testing Strategy (`tests/integration/`)

- `test_e2e_model_degradation_auto_demotion.py`:
  - Seed active profile with baseline returns.
  - Simulate live returns with severe divergence ($TE = 0.08 > 0.05$).
  - Trigger `evaluate_model_degradation()`; assert profile status demoted to `ARCHIVED`, tactical signals demoted to inactive, and alert logged.
- `test_scheduler_eod_governance_cycle.py`:
  - Execute `MediciScheduler.run_all()`; verify `run_shadow_cycle` and `evaluate_model_degradation` execute in correct sequence without throwing exceptions.

---

## 8. Standards Alignment

- **Tooling**: 100% managed via `uv`.
- **Typing**: Strict `mypy` type annotations across all new models, functions, and protocols.
- **Linting & Formatting**: Strict `ruff format` and `ruff check --fix`.
- **Test Coverage**: All new files require $>85\%$ branch coverage; overall suite coverage maintains $>68\%$.
- **Regulatory**: Satisfies **Federal Reserve SR 11-7**, **MiFID II RTS 25/6**, and **SEC Rule 15c3-5**.

# Engineering Specification: Production Strategy Orchestration, Model Registry & Shadow Execution

## 1. Technical Problem Statement
While Medici has institutional-grade backtesting and 4-gate Bayesian optimization engines, the live production strategy runtime (`SignalEngine`, `StrategyRules`, `MediciScheduler`, `src/worker.py`) does not consume optimized strategy configurations. 

This specification establishes:
1. An immutable **Model Registry** (`strategy_profiles` table & service) storing vetted strategy parameter sets with statistical scores ($p_{\text{DSR}}$, $\text{WFE}$, Plateau Breadth, Cliff Risk).
2. A **Dynamic Strategy Hydration Provider** in `SignalEngine` that resolves parameters by `AssetTaxonomy` cluster at runtime.
3. A **Shadow Trading (Canary) Engine** that evaluates live market signals in a parallel virtual ledger, tracking tracking error and execution drift ($\pm 2\sigma$).
4. A **4-Pillar Pre-Trade Guardrail Suite & Emergency Kill-Switch** in `RiskManager` to prevent catastrophic drawdown ($-5\%$ trailing stop), regulatory breach (SPK $\le 25\%$ single-asset limit via Capped HRP), and stale market execution.

---

## 2. Proposed Architecture Changes

```mermaid
flowchart TD
    subgraph ResearchLayer ["Research & Backtesting Layer"]
        OptStore[OptimizerResultStore] --> GateEngine[PerformanceMetrics.evaluate_production_gate]
    end

    subgraph ModelRegistryLayer ["Model Registry & Governance Layer"]
        GateEngine -->|Promote Study| StratService[StrategyProfileService]
        StratService --> StratRepo[(SQLite: strategy_profiles)]
        StratRepo -->|Active Profiles| StratProvider[StrategyProfileProvider]
    end

    subgraph ShadowLayer ["Shadow Trading (Canary Incubation)"]
        LiveMkt[MarketService] --> ShadowEngine[ShadowTradingService]
        StratProvider --> ShadowEngine
        ShadowEngine --> ShadowRepo[(SQLite: shadow_snapshots, shadow_trades)]
        ShadowEngine --> DriftDetector[TrackingError & Slippage Telemetry]
    end

    subgraph ProductionExecutionLayer ["Live Production Execution Layer"]
        StratProvider --> LiveSignalEngine[SignalEngine / StrategyRules]
        LiveSignalEngine --> PreTradeRisk[RiskManager 4-Pillar Gate & KillSwitch]
        PreTradeRisk --> LiveAllocator[PortfolioAllocator Capped HRP]
        LiveAllocator --> LiveOEMS[Notification / OEMS Dispatcher]
    end
```

### Module Changes:
- **`src/core/models.py`**:
  - Add `StrategyProfileStatus` enum (`STAGED`, `ACTIVE`, `ARCHIVED`).
  - Add `StrategyProfile` domain model.
  - Add `ShadowSnapshot`, `ShadowTrade`, `ModelDriftReport`, `KillSwitchState` domain models.
- **`src/persistence/adapters/sqlite_adapter.py` & `src/persistence/`**:
  - Create table `strategy_profiles` with indexes on `taxonomy` and `status`.
  - Create tables `shadow_snapshots` and `shadow_trades`.
  - Add `StrategyProfileRepository` and `ShadowLedgerRepository`.
- **`src/signals/engine.py` & `src/signals/rules/__init__.py`**:
  - Add `StrategyProfileProvider` protocol and dependency injection into `SignalEngine`.
  - Dynamically hydrate rule parameters (`rsi_oversold`, `dip_buy_atr_multiplier`, `profit_take_atr_multiplier`, etc.) based on asset taxonomy.
- **`src/portfolio/risk_manager.py`**:
  - Integrate live trailing portfolio drawdown calculation and emergency cash sweep order generation.
  - Add thread-safe / atomic `KillSwitchManager`.
- **`src/services/strategies.py` & `src/services/shadow.py`**:
  - `StrategyProfileService`: Handles promotion from optimization study, activation, rollback, and list endpoints.
  - `ShadowTradingService`: Daily evaluation of staged strategies with live market data, updating shadow ledger and tracking error.
- **`src/dashboard/routes/strategies.py` & `src/dashboard/routes/shadow.py`**:
  - FastAPI endpoints for strategy promotion, activation, rollback, shadow performance, and kill-switch.
- **`src/worker.py` & `scheduler.py`**:
  - Register `run_shadow_trading_cycle` and live circuit-breaker health check in daily schedule.
- **`src/dashboard-client/`**:
  - Add Strategy Model Registry view & Shadow Trading telemetry dashboard.

---

## 3. Interface Definitions

### A. Data Models (`src/core/models.py`)

```python
class StrategyProfileStatus(str, Enum):
    STAGED = "STAGED"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


class StrategyProfile(BaseModel):
    id: str
    name: str
    taxonomy: AssetTaxonomy
    status: StrategyProfileStatus
    source_study_id: str | None = None
    params: dict[str, Any]
    dsr_p_value: float | None = None
    wfe: float | None = None
    plateau_breadth: float | None = None
    cliff_risk: float | None = None
    created_at: datetime
    promoted_at: datetime | None = None
    promoted_by: str | None = None


class ShadowSnapshot(BaseModel):
    id: str
    profile_id: str
    date: date
    portfolio_value: Decimal
    cash_balance: Decimal
    daily_return: float
    tracking_error: float
    is_drift_detected: bool


class KillSwitchState(BaseModel):
    is_tripped: bool
    tripped_at: datetime | None = None
    tripped_by: str | None = None
    reason: str | None = None
```

### B. Database Schema Migration (`src/persistence/adapters/sqlite_adapter.py`)

```sql
CREATE TABLE IF NOT EXISTS strategy_profiles (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    taxonomy TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'STAGED',
    source_study_id TEXT,
    params TEXT NOT NULL,
    dsr_p_value REAL,
    wfe REAL,
    plateau_breadth REAL,
    cliff_risk REAL,
    created_at TEXT NOT NULL,
    promoted_at TEXT,
    promoted_by TEXT
);
CREATE INDEX IF NOT EXISTS idx_strategy_profiles_taxonomy_status ON strategy_profiles(taxonomy, status);

CREATE TABLE IF NOT EXISTS shadow_snapshots (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    snapshot_date TEXT NOT NULL,
    portfolio_value REAL NOT NULL,
    cash_balance REAL NOT NULL,
    daily_return REAL NOT NULL,
    tracking_error REAL NOT NULL,
    is_drift_detected INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(profile_id) REFERENCES strategy_profiles(id)
);
CREATE INDEX IF NOT EXISTS idx_shadow_snapshots_profile_date ON shadow_snapshots(profile_id, snapshot_date);

CREATE TABLE IF NOT EXISTS shadow_trades (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    action TEXT NOT NULL,
    quantity REAL NOT NULL,
    price REAL NOT NULL,
    simulated_price REAL NOT NULL,
    slippage_pct REAL NOT NULL,
    amount REAL NOT NULL
);
```

### C. API Endpoints (`src/dashboard/routes/strategies.py`, `src/dashboard/routes/shadow.py`)

1. **`POST /api/strategies/promote/{study_id}`**
   - Body: `{"name": "Defensive Macro Q3 Profile", "taxonomy": "DEFENSIVE_MACRO"}`
   - Promotes optimization study to a `STAGED` strategy profile with verified 4-gate metrics.
2. **`GET /api/strategies/profiles`**
   - Query: `?taxonomy=DEFENSIVE_MACRO&status=ACTIVE`
   - Returns list of strategy profiles.
3. **`POST /api/strategies/activate/{profile_id}`**
   - Sets target profile to `ACTIVE`, archiving previous active profile for that taxonomy.
4. **`POST /api/strategies/rollback/{taxonomy}`**
   - Restores the immediately preceding `ARCHIVED` profile for that taxonomy.
5. **`GET /api/shadow/telemetry/{profile_id}`**
   - Returns shadow performance history, tracking error, slippage drift, and canary stability.
6. **`POST /api/portfolio/kill-switch`**
   - Body: `{"tripped": true, "reason": "Emergency market liquidity event"}`
   - Atomically trips the global kill-switch, blocking all order generation and notifying operators.

---

## 4. Test Seams and Acceptance Criteria

### Unit Tests (`tests/unit/`)
1. **`test_strategy_profile_repository.py`**:
   - Verify CRUD operations, state transitions (`STAGED` $\rightarrow$ `ACTIVE` $\rightarrow$ `ARCHIVED`), and atomic rollback.
2. **`test_dynamic_strategy_hydration.py`**:
   - Verify `SignalEngine` dynamically pulls active rule parameters by taxonomy cluster and falls back to standard preset if none is active.
3. **`test_shadow_trading_execution.py`**:
   - Verify daily virtual order execution, tracking error calculation against benchmark returns, and $\pm 2\sigma$ drift alert triggering.
4. **`test_pre_trade_kill_switch.py`**:
   - Verify that when the kill-switch is active or trailing drawdown reaches -5%, buy signals are blocked and emergency liquidation orders are generated.

### Integration Tests (`tests/integration/`)
1. **`test_strategy_promotion_and_activation_flow.py`**:
   - End-to-end test promoting a Bayesian optimization study, staging it in shadow trading, activating it, and verifying live signal parameter change.
2. **`test_kill_switch_api_flow.py`**:
   - Verify `POST /api/portfolio/kill-switch` trips runtime state and blocks subsequent rebalances.

### Performance & Chaos Tests (`tests/performance/`, `tests/chaos/`)
1. **`test_strategy_hydration_perf.py`**:
   - Benchmark strategy hydration latency $< 5\text{ms}$ under concurrent signal evaluations.
2. **`test_kill_switch_concurrency.py`**:
   - Concurrently trigger rebalance requests while tripping the kill-switch to prove zero race conditions.

---

## 5. Migration Plan
1. Schema changes in SQLite adapter are additive (`CREATE TABLE IF NOT EXISTS`), ensuring backward compatibility.
2. If `strategy_profiles` table is empty on startup, the system automatically seeds baseline `ACTIVE` profiles using `STANDARD_TAXONOMY_PRESETS` from `src/market/universes.py`.
3. No downtime required; non-breaking API extensions.

---

## 6. Dependency Analysis
- Uses standard Medici core libraries (`Pydantic`, `FastAPI`, `SQLite3`, `NumPy`, `SciPy`).
- No external heavy dependencies introduced.
- Strict typing enforced with 0 `# type: ignore` suppressions.

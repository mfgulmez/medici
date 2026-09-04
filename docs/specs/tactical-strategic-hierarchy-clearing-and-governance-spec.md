# Engineering Specification: Tactical-Strategic Allocation Hierarchy, Valör Clearing & Model Governance

**Status:** Draft / Ready for Review  
**Date:** 2026-09-04  
**Author:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Aligned ADRs:** ADR 0018, ADR 0019, ADR 0020  
**Regulatory Standards:** Federal Reserve SR 11-7, MiFID II RTS 25 / RTS 6 / RTS 28, CFA GIPS, SPK Portfolio Management Directives  

---

## 1. Technical Problem Statement

Medici's quantitative pipeline combines top-down macroeconomic asset allocation (`Rebalancer`), bottom-up statistical alpha signals (`SignalEngine`), multi-asset execution (`MockOEMS` / `PortfolioTracker`), and model governance (`StrategyProfileService`). 

Without a unified architectural specification bridging these components, four critical failure modes emerge:
1. **Tactical-Strategic Signal Collision**: Uncoordinated interaction between macro rebalancing and technical alpha produces conflicting trades (e.g., rebalance selling an asset class while alpha is buying it), leading to bid-ask spread loss, excessive turnover, and statutory allocation breaches ($W > W_{\max}$).
2. **Valör Clearing Mismatch & Cash Overdraft Risk**: Turkish financial instruments exhibit disparate settlement cycles (BIST Equities $T+2$, TEFAS Funds $T+1 \dots T+3$, FX $T+0/T+1$). Naive reinvestment assuming instant liquidity causes cash overdrafts or unintended margin interest drag in cash-account mandates.
3. **Partial-Fill & Order Lifetime Ambiguity**: Under market liquidity constraints, partially executed orders can leave stale unexecuted balances executing at off-market prices on subsequent days or causing duplicate signal routing.
4. **Regulatory Auditability & Model Decay Gaps**: Under MiFID II RTS 25 and SR 11-7, historical trade recommendations must be point-in-time reproducible. Live active models must have automated circuit breakers to decommission decaying strategies without human intervention.

---

## 2. Proposed Architecture Changes

```mermaid
flowchart TD
    subgraph SignalLayer ["1. Signal & Provenance Layer"]
        MktData[Market Data Stream] --> Engine[SignalEngine]
        ActiveProfile[Active StrategyProfile (Append-Only)] --> Engine
        Engine --> HashEngine[SHA-256 Parameter Hash & Metric Stamp]
        HashEngine --> AlphaSignals[(signals: parameter_hash, trigger_metrics)]
    end

    subgraph HierarchyLayer ["2. Tactical-Strategic Blending & Netting"]
        AlphaSignals --> Blender[Tactical-Strategic Blender]
        MacroTarget[Rebalancer: Target Asset Class Bounds] --> Blender
        Blender -->|Filtered & Sized Orders| NettingBasket[Order Netting Basket]
        MacroTarget -->|Rebalance Drift Orders| NettingBasket
        NettingBasket --> SingleNetOrders[Consolidated Net Orders Per Ticker]
    end

    subgraph ClearingLayer ["3. Valör-Synchronized Clearing & OEMS"]
        SingleNetOrders --> ClearingQueue[Valör-Synchronized Order Queue]
        ClearingQueue -->|Cash Earmark: T_buy >= T_sell + N| OEMS[Execution OEMS / Broker]
        OEMS -->|Partial / Full Fill| StateMachine[Partial-Fill State Machine]
        StateMachine -->|Signal -> CONSUMED| Portfolio[Portfolio Holdings Ledger]
        StateMachine -->|Day-Order Invariance (EOD Cancel)| GarbageCollector[Unfilled Residual Cleanup]
    end

    subgraph GovernanceLayer ["4. Model Governance & Telemetry"]
        Portfolio --> CircuitBreaker[Model Degradation Circuit Breaker]
        CircuitBreaker -->|TE > 2x or Max DD Breach| Demote[Auto Demote ACTIVE -> ARCHIVED & Purge Signals]
        Demote --> BaselinePreset[Revert to Taxonomy Baseline Preset]
    end
```

### Module Modifications:

- **`src/signals/engine.py` & `src/signals/models.py`**:
  - Integrate deterministic SHA-256 parameter hashing over active indicator rule dictionaries.
  - Stamp every generated `Signal` with `parameter_hash`, `model_version`, and `trigger_metrics` (RSI, ATR ratio, bar close).
- **`src/portfolio/allocator.py` & `src/portfolio/rebalancer.py`**:
  - Implement `TacticalStrategicBlender`: Macro asset-class weight bounds ($W_{\min}, W_{\max}$) act as hard risk constraints.
  - Implement `WithinClassRotationFilter`: Tactical BUY signals in overweight asset classes are suppressed from unallocated cash and allowed only via within-class funded rotations.
- **`src/execution/oems.py` & `src/execution/order_netting.py`**:
  - Implement `OrderNettingBasket`: Internal crossing consolidating alpha and rebalance order legs into a single net order per ticker.
  - Implement `ValorClearingQueue`: Enforces Non-Margin Clearing Invariance ($T_{\text{settle\_buy}} \ge T_{\text{settle\_sell}}$) and manages forward cash earmarks.
  - Implement `DayOrderExpiryHandler`: Automatically expires unfilled residual limit quantities at market close (EOD).
- **`src/services/strategies.py` & `src/services/shadow.py`**:
  - Implement `ModelDegradationCircuitBreaker`: Telemetry monitor checking rolling 20-day tracking error and peak-to-trough drawdown against backtest bounds.
  - Triggers automatic demotion to `ARCHIVED`, purges active signals (`is_active = 0`), and alerts user.
- **`src/dashboard-client/`**:
  - Render cryptographic model audit badge (`🛡️ SHA-256 Hash`) and trigger explainability breakdown in signal details.
  - Add Valör Cash Timeline widget displaying settled and unsettled receivables across $T+0 \dots T+3$.

---

## 3. Interface Definitions

### 3.1. Data Models (`src/core/models.py`)

```python
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class OrderDirection(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class SignalAuditTrail(BaseModel):
    signal_id: str
    ticker: str
    strategy_profile_id: str
    parameter_hash: str = Field(
        ..., description="Canonical SHA-256 hash of indicator rules"
    )
    model_version: str
    taxonomy: str
    trigger_metrics: dict[str, float] = Field(
        default_factory=dict,
        description="Snapshot of exact indicator values at bar close (e.g., rsi, atr_ratio, price)",
    )
    generated_at: datetime


class NetOrderItem(BaseModel):
    ticker: str
    direction: OrderDirection
    net_quantity: Decimal
    alpha_quantity: Decimal
    rebalance_quantity: Decimal
    estimated_price: Decimal
    gross_value: Decimal


class ValorEarmark(BaseModel):
    id: str
    sell_order_id: str
    ticker: str
    receivable_amount: Decimal
    trade_date: date
    value_date: date
    earmarked_for_buy_order_id: str | None = None
    is_settled: bool = False


class CircuitBreakerStatus(BaseModel):
    profile_id: str
    taxonomy: str
    is_tripped: bool
    rolling_20d_tracking_error: float
    tracking_error_threshold: float
    peak_to_trough_drawdown: float
    max_drawdown_tolerance: float
    tripped_reason: str | None = None
    evaluated_at: datetime
```

### 3.2. Core Function Signatures & Interfaces

```python
class OrderNettingBasket:
    @staticmethod
    def net_orders(
        alpha_orders: list[dict[str, Any]],
        rebalance_orders: list[dict[str, Any]],
    ) -> list[NetOrderItem]:
        """Consolidates alpha and rebalance order legs into a single net order per ticker.
        
        Opposite directions on the same ticker net out (|Buy - Sell|).
        Same directions combine additively.
        """
        ...


class ValorClearingQueue:
    def register_sale(
        self,
        order_id: str,
        ticker: str,
        amount: Decimal,
        trade_date: date,
        clearing_days: int,
    ) -> ValorEarmark:
        """Records expected cash receivables maturing on trade_date + clearing_days."""
        ...

    def can_fund_purchase(
        self,
        required_amount: Decimal,
        purchase_settlement_date: date,
    ) -> tuple[bool, list[str]]:
        """Validates that available settled cash + earmarked receivables maturing <= purchase_settlement_date
        fully cover the purchase amount.
        """
        ...


class ModelCircuitBreakerEvaluator:
    def evaluate(
        self,
        profile_id: str,
        live_returns: list[float],
        backtest_benchmark_returns: list[float],
        max_dd_tolerance: float,
    ) -> CircuitBreakerStatus:
        """Evaluates live strategy tracking error and drawdown; trips if thresholds are breached."""
        ...
```

### 3.3. API Endpoints

- `GET /api/signals/{signal_id}/audit-trail`
  - Returns `SignalAuditTrail` with SHA-256 parameter hash and trigger metrics.
- `GET /api/portfolio/valor-timeline`
  - Returns unsettled and settled cash balances across $T+0 \dots T+3$ timeline.
- `GET /api/strategies/circuit-breakers`
  - Returns telemetry health status of all active strategy profiles.

---

## 4. Test Seams & Acceptance Criteria

### 4.1. Unit Tests (`tests/unit/`)
- `tests/unit/test_order_netting_basket.py`:
  - **Opposite-Direction Crossing**: Alpha BUY 100 shares + Rebalance SELL 60 shares $\rightarrow$ Net BUY 40 shares.
  - **Complete Offset**: Alpha BUY 50 shares + Rebalance SELL 50 shares $\rightarrow$ 0 Net order (suppressed).
  - **Additive Consolidation**: Alpha BUY 30 shares + Rebalance BUY 20 shares $\rightarrow$ Net BUY 50 shares.
- `tests/unit/test_valor_clearing_queue.py`:
  - **Non-Margin Invariance**: Verify $T+2$ proceeds cannot fund a $T+0$ money market buy on date $T$.
  - **Scheduled Buy Maturity**: Verify $T+2$ proceeds can fund a $T+2$ purchase maturing on or after $T+2$.
  - **Cancelled Order Release**: Rejection or cancellation instantly releases earmarked cash blocks.
- `tests/unit/test_parameter_hash_stamping.py`:
  - Verify deterministic canonical SHA-256 hashing across dictionary key order permutations.
  - Verify parameter mutation changes hash.
- `tests/unit/test_model_circuit_breaker.py`:
  - Verify tracking error $>2\times$ benchmark trips circuit breaker, archives profile, and sets `is_active = 0`.

### 4.2. Integration & Regression Tests (`tests/integration/`)
- `tests/integration/test_tactical_strategic_blending_pipeline.py`:
  - Verify tactical BUY in overweight asset class is rejected from unallocated cash and allowed only if funded by within-class liquidation.
  - Verify partial fills transition signals to `CONSUMED` and EOD cleanup cancels unexecuted balances without overnight leakage.

---

## 5. Migration Plan

### 5.1. Database Schema Updates (`src/persistence/adapters/sqlite_adapter.py`)
1. Add columns to `signals` table:
   - `parameter_hash TEXT DEFAULT ''`
   - `trigger_metrics TEXT DEFAULT '{}'`
2. Add index on `signals(parameter_hash)` for instant audit queries.
3. Add table `valor_earmarks`:
   - `id TEXT PRIMARY KEY`, `sell_order_id TEXT`, `ticker TEXT`, `amount REAL`, `trade_date TEXT`, `value_date TEXT`, `is_settled INTEGER`.
4. Backward Compatibility: All existing historical signals default to `parameter_hash = ''` and `trigger_metrics = '{}'`.

---

## 6. Dependency Analysis

- **Internal Modules**:
  - `src/signals/engine.py` $\leftrightarrow$ `src/core/models.py`
  - `src/portfolio/allocator.py` $\leftrightarrow$ `src/portfolio/rebalancer.py` $\leftrightarrow$ `src/execution/oems.py`
  - `src/services/strategies.py` $\leftrightarrow$ `src/persistence/adapters/sqlite_adapter.py`
- **External Dependencies**:
  - No new dependencies. Standard Python 3.12 library (`hashlib`, `json`, `datetime`, `decimal`), FastAPI, Pydantic v2, SQLite.

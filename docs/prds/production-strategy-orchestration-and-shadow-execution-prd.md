# Product Requirements Document (PRD): Production Strategy Orchestration, Model Registry & Shadow Execution

**Document ID:** `PRD-2026-006`  
**Status:** In Review  
**Target Release:** Medici v2.6  
**Author:** AI Pair Programmer / Medici Architecture Team  
**Date:** 2026-09-04  

---

Currently, Medici possesses an advanced quantitative backtest and Bayesian parameter optimization engine with statistical validation gates (DSR, WFE, Plateau Breadth, Cliff Risk). However, the live production strategy execution system (`src/signals/engine.py`, `src/signals/rules/`, `scheduler.py`, `src/worker.py`) is decoupled from these optimization outputs. It relies on hardcoded static default parameters or manual config overrides.

To align with institutional quantitative asset management standards (GIPS, CFA Institute, Model Risk Management SR 11-7, SEC Rule 15c3-5, Basel III/IOSCO):
1. There is no formal **Model Registry** to stage, version, and promote vetted quantitative strategy profiles with complete parameter provenance.
2. There is no **Shadow Trading (Canary Incubation)** ledger to evaluate real-time forward execution slippage and model drift against backtest simulations before live capital commitment.
3. Live signal generation does not dynamically hydrate parameters per **Asset Taxonomy** (`BIST_EQUITY`, `TEFAS_VARIABLE`, `DEFENSIVE_MACRO`, `COMMODITY_METALS`).
4. Live execution requires institutional pre-trade risk controls (Trailing Drawdown Circuit Breakers, SPK $\le 25\%$ single-asset Capped HRP, stale data gates, and an emergency Kill-Switch).

---

## 2. Goals and Non-Goals

### Goals
- **Model Registry & Profile Lifecycle (`strategy_profiles`)**: Provide a 3-stage lifecycle (`RESEARCH` $\rightarrow$ `STAGED/SHADOW` $\rightarrow$ `ACTIVE`) with immutable audit trails linking every parameter profile to its source optimization study ID.
- **Dynamic Taxonomy-Based Hydration**: Allow `SignalEngine` and `StrategyRules` to dynamically load active parameter profiles by asset taxonomy cluster.
- **Real-Time Shadow Trading Ledger**: Maintain an isolated parallel ledger executing live signals with real-time market quotes, calculating live tracking error and slippage drift with statistical confidence intervals ($\pm 2\sigma$).
- **4-Pillar Pre-Trade Guardrails & Kill-Switch**:
  - Trailing Drawdown Circuit Breaker ($-5\%$ from peak equity triggers automatic lockout and cash sweep).
  - Capped HRP Portfolio Rebalancer enforcing SPK $\le 25\%$ single-asset limit.
  - Data Freshness Gate (blocks order generation on stale data $>24\text{h}$ or market holidays).
  - Hard Kill-Switch (manual API/UI panic button + automated error surge trip).
- **Frontend Strategy Governance UI**: Enable 1-click promotion, shadow performance monitoring, and live circuit breaker telemetry in the dashboard.

### Non-Goals
- Automated execution via direct broker FIX/DMA protocols without human-in-the-loop or advisory notifications (Medici remains an advisory & portfolio intelligence platform producing staged orders and verified signals).
- Intra-second high-frequency trading (Medici operates on daily end-of-day and valör-synchronized schedules: 13:30 TRT TEFAS cut-off and 18:00 TRT BİST close).

---

## 3. User Stories & Use Cases

### User Story 1: Quantitative Researcher / Portfolio Manager Promoting a Vetted Model
*As a portfolio manager, after running a Bayesian optimization study that passes all 4 Production Readiness Gates, I want to promote the study to the Model Registry with 1 click so that it enters the Shadow Trading incubation stage with complete provenance.*

### User Story 2: Live Signal Generation with Taxonomy Sweet Spots
*As an automated scheduler, when evaluating daily signals for portfolio assets, I want the SignalEngine to dynamically resolve parameters according to each asset's taxonomy profile (e.g. Defensive Macro vs. BİST Equities) so that each asset class trades according to its optimal empirical plateau.*

### User Story 3: Shadow Trading Drift Telemetry
*As a risk manager, I want to view a side-by-side comparison of Shadow vs. Backtested equity curves and real-time tracking error so that I can detect alpha decay or execution drift before activating real capital.*

### User Story 4: Emergency Risk Kill-Switch & Circuit Breaker Lockout
*As an investor, if the live portfolio suffers a -5% trailing drawdown or abnormal market conditions occur, I want the system to immediately halt buy signals, liquidate risk assets into money market funds (TIV/PPF), and alert me via email/webhook.*

---

## 4. Acceptance Criteria

1. **Model Registry Schema & Endpoints**:
   - `strategy_profiles` table exists in persistence layer storing `id`, `name`, `taxonomy`, `params`, `status` (`STAGED`, `ACTIVE`, `ARCHIVED`), `source_study_id`, `created_at`, `promoted_at`, and statistical metrics (`dsr_p_value`, `wfe`, `plateau_breadth`).
   - Endpoints: `POST /api/strategies/promote/{study_id}`, `GET /api/strategies/profiles`, `POST /api/strategies/activate/{profile_id}`, `POST /api/strategies/rollback/{taxonomy}`.
2. **Strategy Dynamic Hydration**:
   - `SignalEngine` accepts an optional `StrategyProfileProvider` or queries active profiles from database/registry.
   - Falls back gracefully to `STANDARD_TAXONOMY_PRESETS` if database profile is not found.
3. **Shadow Trading Engine**:
   - `ShadowTrader` service records daily virtual orders, execution prices, and daily snapshots into `shadow_snapshots` and `shadow_trades`.
   - Computes daily tracking error: $\text{TE} = \sqrt{\frac{1}{N-1}\sum (r_{\text{shadow}} - r_{\text{backtest}})^2}$.
   - Triggers warning if tracking error exceeds $2 \times \sigma_{\text{backtest}}$.
4. **Pre-Trade Risk Controls**:
   - `RiskManager` evaluates portfolio trailing drawdown against peak equity; if $\ge 5.0\%$, sets `CircuitBreakerStatus.CIRCUIT_BREAKER_ACTIVE` and locks buy orders for 10 bars.
   - `CappedHRP` redistributes portfolio weights so no single asset exceeds 25%.
   - Kill-switch endpoint `POST /api/portfolio/kill-switch` immediately freezes all active trading signals and notifies user.
5. **Quality & Test Coverage**:
   - Test suite coverage remains $\ge 68\%$ with 0 regressions.
   - Strict static typing passes `mypy src` with 0 issues.
   - Frontend passes `vitest`, `tsc --noEmit`, and `vite build`.

---

## 5. Technical Constraints

- **Backend**: Python 3.12+, FastAPI, SQLite (`src/persistence/adapters/sqlite_adapter.py`), ARQ Worker (`src/worker.py`), Pydantic v2.
- **Frontend**: React 19, TypeScript, TailwindCSS v4, Vite, TanStack Query.
- **Timing & Schedule**: Fully compliant with Istanbul time (TRT, UTC+3), BİST trading calendar (`src/core/calendar.py`), and TEFAS 13:30 order cut-off times.

---

## 6. Dependencies

| Module | Impact / Requirement |
| :--- | :--- |
| `src/core/models.py` | Add `StrategyProfile`, `ShadowSnapshot`, `ShadowTrade`, `KillSwitchStatus` models. |
| `src/persistence/` | Add `StrategyProfileRepository` and `ShadowLedgerRepository`. |
| `src/signals/engine.py` | Add dynamic profile hydration based on `AssetTaxonomy`. |
| `src/portfolio/risk_manager.py` | Integrate trailing drawdown circuit breaker and kill-switch state. |
| `src/worker.py` / `scheduler.py` | Add scheduled shadow trading ledger update job. |
| `src/dashboard-client/` | Add Strategy Profiles & Shadow Trading monitoring view. |

---

## 7. Security Considerations

- **Authorization & Entitlements**: Promoting strategy profiles, activating models, or toggling the emergency kill-switch requires elevated role/permission (`require_feature("strategy_management")` / `AdminRole`).
- **Audit Logging**: All profile state transitions (`STAGED` $\rightarrow$ `ACTIVE` $\rightarrow$ `ARCHIVED`), parameter modifications, and kill-switch activations are recorded in immutable audit logs with timestamp and user ID.

---

## 8. Performance Requirements

- **Profile Resolution Latency**: Fetching and hydrating an active strategy profile must take $< 5\text{ms}$ (cached in memory with local SQLite fallback).
- **Shadow Ledger Update Latency**: Daily shadow portfolio valuation across 50 assets must complete in $< 100\text{ms}$.
- **Kill-Switch Response**: Triggering the kill-switch must execute atomically in $< 50\text{ms}$ across all active worker instances.

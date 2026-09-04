# ADR 0022: Execution Telemetry Harness, Real Shadow Mark-to-Market Valuation, and Model Degradation Telemetry

**Status**: Accepted  
**Date**: 2026-09-04  
**Context**: Institutional audit of Medici backtest-to-live strategy deployment pipeline.

---

## 1. Context

In `analysis_results.md`, forensic code inspection revealed that while Medici possesses an advanced model governance architecture (Model Registry, `ShadowTradingService`, `ModelDegradationCircuitBreaker`, and `ValorClearingQueue`), the operational arteries in production were compromised by synthetic placeholders:
1. `ShadowTradingService.run_shadow_cycle()` evaluated daily returns and tracking error via hardcoded constants (`daily_ret = 0.001`, `te = 0.002`).
2. `ModelDegradationCircuitBreaker.evaluate_profile_health()` was invoked with empty return vectors (`live_returns=[]`, `backtest_returns=[]`), rendering SR 11-7 model risk governance ineffective.
3. Neither canary shadow valuation nor degradation circuit breaker evaluations were registered in `MediciScheduler` or the ARQ worker cron jobs.

Institutional quant standards (**Federal Reserve SR 11-7**, **SEC Rule 15c3-5**, **MiFID II RTS 25**) mandate that execution and telemetry integrity strictly precede alpha complexity.

---

## 2. Decisions

### D1: Explicit Virtual Ledger for Shadow Trading (Digital Twin)
- `ShadowTradingService` shall maintain an explicit virtual holdings ledger (`shadow_holdings`) in SQLite for each `STAGED` strategy profile.
- Virtual orders triggered by staged strategy rules shall be simulated at the closing price of the evaluation bar, applying BIST lot sizing, discrete dust sweeps, and empirical slippage models.
- Daily shadow portfolio valuation shall be computed strictly mark-to-market:
  $$\text{NAV}_t = \text{Cash}_t + \sum_{i} Q_{i,t} \cdot P_{i,t}^{\text{close}}$$
- Tracking error ($TE$) and drift alerts shall be calculated against real daily percentage returns ($R_t = \frac{\text{NAV}_t - \text{NAV}_{t-1}}{\text{NAV}_{t-1}}$).

### D2: Self-Contained Model Registry Provenance
- At the moment of profile promotion (`POST /api/strategies/promote/{study_id}`), the candidate's canonical in-sample daily return vector ($\vec{r}_{\text{backtest}}$) shall be extracted from `OptimizerResultStore` and stored directly inside the `strategy_profiles` record as a compressed JSON field (`baseline_daily_returns`).
- This decouples live circuit breaker monitoring from volatile backtest optimization cache files, guaranteeing point-in-time autonomy for model governance.

### D3: EOD Governance Automation Schedule
- `MediciScheduler` (`scheduler.py`) and ARQ worker (`src/worker.py`) shall introduce two dedicated post-market cron tasks:
  1. `run_shadow_cycle` at **18:40 TRT** (immediately following daily price cache completion).
  2. `evaluate_model_degradation` at **18:45 TRT** (prior to daily summary report dispatch at 19:00 TRT).
- If tracking error exceeds the $2\sigma$ threshold or live portfolio drawdown exceeds the tolerance limit (15%), the degradation breaker shall immediately demote the profile to `ARCHIVED`, purge active tactical signals, and dispatch a high-priority system alert.

---

## 3. Consequences

### Positive
- Eliminates synthetic mock data from canary staging; shadow performance metrics become 100% statistically trustworthy.
- Enforces automated Federal Reserve SR 11-7 compliance with continuous, unattended model degradation monitoring.
- Guarantees zero runtime dependency on optimizer scratch files for live risk governance.

### Negative / Trade-offs
- Adds a new database table (`shadow_holdings`) and minor daily compute overhead during the 18:40 TRT EOD cycle.
- Strategy profiles with short backtest histories must have a minimum of 20 historical return bars to pass baseline validation.

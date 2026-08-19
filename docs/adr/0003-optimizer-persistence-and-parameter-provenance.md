# 0003 - Optimization Study Persistence, Parameter Provenance, and Entitlement Gating

**Status**: Accepted  
**Date**: 2026-08-18  

## Context

Medici's backtest subsystem (src/backtest/) provides strategy validation and parameter optimization across Turkish mutual funds and BIST equities. While deterministic single-run backtest results are stored in data/backtest_results/ via BacktestResultStore, parameter optimization runs (OptimizationResult) were previously transient in-memory evaluations. Furthermore, the frontend client (src/dashboard-client/) exhibited four key architectural gaps:

1. **Lack of Optimization Persistence**: Users could not view past optimization studies, compare candidate rankings across runs, or retain parameter search results.
2. **Broken Parameter Provenance Flow**: The optimizer candidate row included an un-implemented "Test" stub (`applyOptParams`), preventing optimal thresholds (e.g. RSI oversold, ATR buy/sell multipliers) from being injected into the standard backtest engine.
3. **Missing Strategy Overrides in UI**: The standard backtest form hardcoded indicator thresholds and lacked user-adjustable inputs for strategy indicators.
4. **Sub-optimal Entitlement & Error Handling**: Structured `403 FEATURE_LOCKED` and `429 TIER_QUOTA_EXCEEDED` error payloads rendered as `[object Object]` toasts with no proactive visual gating on premium features.

## Decision

We establish the following architectural standards and components:

### 1. Dedicated `OptimizerResultStore` & REST Boundaries
- Implement an `OptimizerResultStore` in `src/backtest/result_store.py` persisting to `data/optimizer_results/` with format `opt_{timestamp}_{method}_{objective}.json`.
- Maintain a thread-safe atomic index (`_index.json`) using `FileLock` containing metadata: `id`, `saved_at`, `method`, `objective`, `total_combinations`, `best_score`, `best_params`, `p_value`, and `is_statistically_significant`.
- Expose dedicated endpoints in `src/dashboard/routes/backtest.py`:
  - `GET /optimize/history` (lists recent studies)
  - `GET /optimize/result/{result_id}` (retrieves full study details and top candidate matrices)
- Implement automatic auto-saving on completion with a capped rolling window (50 most recent studies).

### 2. Strategy Parameter Overrides & Provenance Linking
- Extend `BacktestRequest` and `BacktestConfig` to accept explicit `StrategyParams` overrides:
  - `rsi_oversold: int` (default: 30)
  - `dip_buy_atr_multiplier: float` (default: 2.0)
  - `profit_take_atr_multiplier: float` (default: 3.0)
  - `source_optimization_id: str | None` (provenance tracking)
- Add an **Advanced Strategy Parameters** collapsible accordion in `BacktestForm.jsx`.
- When a user selects **"Apply / Test"** on an optimizer candidate:
  1. Hydrate the strategy parameters form fields.
  2. Switch active view to `Standard Backtest`.
  3. Display a dismissible provenance indicator linking back to the source study ID.

### 3. Context-Aware History Sidebar
- In **Standard Mode**: Sidebar displays deterministic backtest runs via useBacktestHistory().
- In **Optimize Mode**: Sidebar displays past optimization studies via useOptimizerHistory().
- Clicking an optimization history item loads the saved candidate matrix and statistical significance metrics without re-computation.
- In **Compare Mode**: Restricted strictly to standard backtests to preserve metric delta integrity.

### 4. Dual Entitlement Gating (Proactive & Reactive)
- **Proactive Gating**: Render 🔒 PRO badges on premium controls (Bayesian Optimization, Walk-Forward, Monte Carlo) in the React frontend. Selecting gated controls opens UpgradeModal with context.
- **Reactive Fallback**: In the global API client / mutation catch blocks, parse structured error dictionaries and open UpgradeModal with the server's message and upgrade_url instead of stringifying detail to [object Object].

## Consequences

### Positive
- **Complete Optimization Lifecycle**: Users can review historical optimization studies, audit statistical significance (p-value), and re-run standard backtests with discovered parameters.
- **Data Integrity**: Separating data/backtest_results/ and data/optimizer_results/ prevents index schema corruption and keeps single-run compare logic clean.
- **Improved UX & Conversion**: Proactive badges and structured entitlement handlers guide free-tier users to upgrade without frustrating execution failures.

### Negative / Trade-offs
- Two separate index files (data/backtest_results/_index.json and data/optimizer_results/_index.json) must be managed and locked independently.
- Additional form state complexity in BacktestForm.jsx to synchronize manual inputs, default signal thresholds, and optimizer overrides.
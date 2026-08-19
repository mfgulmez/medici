# ADR 0004: Backtest System Hardening — Industry Standards Compliance

**Status**: Accepted
**Date**: 2026-08-19
**Context**: Code review of the backtest and optimization system against quantitative finance industry standards.

## Context

A comprehensive code review of `src/backtest/` identified that the system has strong foundational architecture (look-ahead bias guards, dynamic slippage, valör/stopaj, Walk-Forward Analysis, Monte Carlo validation) but has specific gaps preventing institutional-grade confidence. A Socratic design session stress-tested the review recommendations and produced prioritized decisions.

## Decisions

### D1: Volume Data Plumbing (Priority: Immediate)

**Decision**: Propagate real BIST volume data from Yahoo Finance v8 API through the data pipeline instead of using the hardcoded `1_000_000.0` placeholder.

**Rationale**: The market impact model (`√(order_value / volume)`) exists and is correct, but receives uniform fake input, producing uniformly wrong slippage for BIST equities. Volume data is already present in the Yahoo API response payload but discarded at the adapter layer.

**Changes**:
- Add `volume: int | None = None` to `PricePoint` in `src/core/models.py`
- Extract `volume` in `BISTAdapter.get_stock_history()` from `quote.get("volume", [])`
- Store volume in `HistoricalDataLoader` alongside price data
- Replace hardcoded return in `get_volume()` with actual stored volume (fallback to 1M if unavailable)

### D2: Lightweight Strategy Decoupling (Priority: Short-term)

**Decision**: Add `get_tunable_params()` method to `StrategyRules` and update `optimizer.py` and `sensitivity.py` to read from it, instead of hardcoding parameter names.

**Rationale**: Full strategy-as-protocol registry is YAGNI with only one active strategy. But the current tight coupling means adding strategy #2 would require modifying optimizer internals. A single method extraction moves the source of truth for parameter names to one file without over-engineering.

**Deferred**: Full `Strategy` protocol with `evaluate()` + `get_tunable_params()` — deferred until strategy #2 is planned.

### D3: Test Coverage Strategy (Priority: Short-term)

**Decision**: Prioritize test types by risk, not just coverage percentage:

1. Known-answer metric tests for `metrics.py` (verify Sharpe/Sortino math against spreadsheet)
2. Walk-forward window splitting tests (train/test date non-overlap)
3. Sensitivity analysis smoke test (verify refactored code runs)
4. Monte Carlo statistical property tests (p-value distribution, CI width)
5. Look-ahead bias detection test (cheating strategy should produce unrealistic returns)

**Deferred**: `plotter.py` tests (HTML output, low risk).

### D4: Targeted God Function Refactoring (Priority: Short-term)

**Decision**: Refactor only `_generate_report` (engine.py, ~270 lines) and `execute_trade` (simulator.py, ~275 lines) as prerequisites for writing effective unit tests. Defer the other 5 god functions.

**Rationale**: These two functions are the primary blockers for test coverage — their monolithic structure prevents testing individual metric calculations and cost model components in isolation.

### D5: Survivorship Bias Handling (Priority: Medium-term)

**Decision**: Implement benchmark data availability validation per-date as a quick win. Full point-in-time universe snapshots deferred pending data source feasibility assessment.

**Rationale**: Dynamic list fetching (current TEFAS/BIST lists) solves UX but worsens survivorship bias for backtesting. Industry standard requires knowing what was available on each historical date. Since the user provides `funds_to_trade`, the immediate risk is in benchmark calculations (hardcoded `BENCHMARK_FUNDS`), not the user's selection.

### D6: Monte Carlo Deduplication (Priority: During MC testing sprint)

**Decision**: Extract shared simulation loop from `shuffle_trades` and `bootstrap_returns` into `_run_simulation(sampling_fn)`. Fold into the Monte Carlo test coverage work.

## Consequences

- **Positive**: Volume fix immediately improves BIST equity backtest accuracy. Test coverage work will catch latent bugs in the most critical validation modules. Lightweight strategy decoupling makes future expansion cheaper.
- **Negative**: Survivorship bias remains partially unaddressed until point-in-time universe data sources are evaluated. Five god functions remain large but functional.
- **Risk**: The `PricePoint.volume` field addition touches a model with 97 graph connections — requires careful testing of downstream consumers.

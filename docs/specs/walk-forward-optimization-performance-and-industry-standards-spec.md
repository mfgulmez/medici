# Engineering Specification: Walk-Forward Optimization Performance Hardening & Industry Standards Compliance

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Related ADRs:** [ADR 0004: Backtest System Hardening & Industry Standards](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md), [ADR 0012: Dynamic Universe & Asset Optimization](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0012-dynamic-universe-selection-and-portfolio-weight-optimization.md), [ADR 0013: Point-in-Time Signal Lifecycle](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0013-point-in-time-signal-lifecycle-and-execution-parity.md)  
**Date:** 2026-09-01  

---

## 1. Technical Problem Statement

Medici's **Walk-Forward Optimization (WFO)** and parameter search pipeline in [`src/backtest/`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/) suffer from severe computational inefficiencies and architecture bottlenecks:

1. **Discarded Intermediate In-Sample Validation (Major Bottleneck):**
   * During rolling Walk-Forward Analysis, on each rolling in-sample (IS) training window (e.g., 8 to 24 windows), [`WalkForwardAnalyzer.run()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/walk_forward.py) calls [`train_optimizer.optimize(..., method="grid")`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py).
   * Upon completing the parameter sweep, `StrategyOptimizer.optimize` automatically triggers `_validate_top_candidates(top_n=5)`.
   * For every training window, `_validate_top_candidates`:
     * Re-runs full backtest simulations from scratch for the top 5 parameter candidates.
     * Executes **100 Monte Carlo trade shuffle simulations per candidate** (500 simulations per window).
     * Computes parameter sensitivity and stability scores.
   * **Flaw:** `WalkForwardAnalyzer` immediately discards all top candidate validations and stability reports, retaining only `best_params`. In our baseline profile (8 windows, 9 parameter combinations), this ran **40 redundant backtests** and **4,000 discarded Monte Carlo runs**, consuming **38% of total execution time (~8.47s)**.

2. **Redundant Duplicate Simulation Passes across Grid, Random, and Bayesian Optimizers:**
   * In [`StrategyOptimizer.optimize`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py), candidates are already simulated in the main loop (`res = engine.run(funds)`).
   * When `top_n > 0`, `_validate_top_candidates` re-instantiates `BacktestEngine` and re-runs `eng.run(funds)` a second time instead of reusing the already computed `BacktestResult` instances.

3. **Intra-Bar Redundant Indicator Recalculation:**
   * On every simulated bar, [`TechnicalIndicators.atr`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/indicators.py) is invoked independently up to 4 times for the same asset with identical lookback windows (by `StrategyRules`, `StopLossRule`, and `PortfolioAllocator`).
   * Each invocation executes list-comprehension float conversions (`[float(p) for p in prices]`) over hundreds of historical bars. In an 8-window WFO run, ATR alone was calculated **11,883 times**.

4. **Inefficient Type Roundtripping in Market Regime Detection:**
   * [`CompositeRegimeDetector.detect_regime`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/regime_detector.py) performs `[Decimal(str(p.price)) for p in proxy_history]` on every daily step (9,338+ calls), incurring ~560,000 redundant `Decimal -> str -> Decimal` allocations.

---

## 2. Quantitative Finance & Industry Standards Compliance

* **Robert Pardo (*The Evaluation and Optimization of Trading Strategies*, 2008):**
  * In Walk-Forward Analysis, in-sample training windows serve strictly for objective parameter selection ($\max f(\theta)$). 
  * Robustness validation (Walk-Forward Efficiency $\text{WFE} = \text{Avg OOS Return} / \text{Avg IS Return}$, rolling maximum drawdown, and Monte Carlo trade permutations) must be applied to the **stitched Out-of-Sample (OOS) equity stream**, not intermediate discarded training folds.
* **Marcos López de Prado (*Advances in Financial Machine Learning*, 2018):**
  * Parameter search engines must practice strict memoization of simulation states to prevent $O(2N)$ execution costs.
* **LEAN / VectorBT / Zipline Standards:**
  * Technical indicators are deterministic bar-level features that must be cached within the daily simulation context (`SignalContext`) to prevent duplicate intra-bar execution.

---

## 3. Proposed Architecture Changes

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              MEDICI OPTIMIZATION PIPELINE                              │
├──────────────────────────────────┬─────────────────────────────────────────────────────┤
│ src/backtest/walk_forward.py     │ Pass top_n=0 to train_optimizer; validate OOS only  │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/optimizer.py        │ Memoize BacktestResult; eliminate re-simulations in  │
│                                  │ _validate_top_candidates across Grid/Random/Bayesian │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/signals/models.py            │ Add intra-bar indicator memoization cache to        │
│                                  │ SignalContext (zero cross-bar state leakage)        │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/signals/indicators.py        │ Fast vectorized / cached ATR & volatility routines  │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/signals/regime_detector.py   │ Eliminate Decimal-to-string-to-Decimal conversions  │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/portfolio/allocator.py       │ Reuse cached ATR from SignalContext when available   │
└──────────────────────────────────┴─────────────────────────────────────────────────────┘
```

---

## 4. Detailed Component Specifications

### 4.1. `WalkForwardAnalyzer` In-Sample Bypass (`src/backtest/walk_forward.py`)

In `WalkForwardAnalyzer.run()`:
```python
# Optimize on training window with top_n=0 to bypass intermediate Monte Carlo & redundant top_n simulations
opt_res = train_optimizer.optimize(
    funds,
    param_grid,
    method="grid",
    objective=objective,
    top_n=0,
)
```

### 4.2. Single-Pass Memoization in `StrategyOptimizer` (`src/backtest/optimizer.py`)

1. In `StrategyOptimizer.optimize` and `_run_bayesian_optimization`:
   * Store `(score, record, res)` in memory during candidate evaluation.
   * Pass the top evaluated `(record, res)` pairs directly to `_validate_top_candidates`.
2. Refactor `_validate_top_candidates`:
   * If `top_n <= 0` or candidates list is empty, return immediately `([], None, None, None)`.
   * For top candidates, use the already simulated `res: BacktestResult` to run `mc_validator.shuffle_trades(res)` and compute stability, completely eliminating the second `eng.run(funds)` call.

### 4.3. Intra-Bar Feature Cache in `SignalContext` (`src/signals/models.py`)

Extend `SignalContext` with an ephemeral intra-bar indicator dictionary:
```python
@dataclass
class SignalContext:
    asset_code: str
    asset_type: AssetType
    current_price: Decimal
    cost_basis: Decimal = Decimal("0.0")
    price_history: list[PricePoint] = field(default_factory=list)
    macro_indicators: dict[str, Decimal] = field(default_factory=dict)
    _indicator_cache: dict[str, Any] = field(default_factory=dict)

    def get_cached_indicator(
        self, key: str, compute_fn: typing.Callable[[], Any]
    ) -> Any:
        """Fetch precomputed indicator for this bar or compute and memoize."""
        if key not in self._indicator_cache:
            self._indicator_cache[key] = compute_fn()
        return self._indicator_cache[key]
```

### 4.4. Fast Indicator Math & Regime Streamlining

1. In `src/signals/rules/` and `src/portfolio/allocator.py`:
   * Access ATR via `ctx.get_cached_indicator(f"atr_{period}", lambda: TechnicalIndicators.atr(...))`.
2. In `src/signals/regime_detector.py`:
   * Replace `prices = [Decimal(str(p.price)) for p in proxy_history]` with direct extraction: `prices = [p.price for p in proxy_history]`.

---

## 5. Interface Definitions & Data Models

All external interfaces and schemas remain **100% backwards-compatible**:
* `OptimizationResult` schema in [`src/backtest/models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py) remains unchanged.
* `WalkForwardResult` schema remains unchanged.
* API route `/api/backtest/optimize` and `/api/backtest/run` contracts remain unchanged.

---

## 6. Test Seams & Acceptance Criteria

### 6.1. Unit & Regression Tests
* **Test File:** `tests/unit/test_walk_forward.py` & `tests/unit/test_optimizer.py`
* **Acceptance Criteria:**
  1. `WalkForwardAnalyzer.run()` executes in-sample optimization with `top_n=0` without invoking `MonteCarloValidator`.
  2. `StrategyOptimizer.optimize(method="grid")` with `top_n=5` produces identical scores and Monte Carlo $p$-values without calling `create_engine_with_params` or `eng.run(funds)` twice for top candidates.
  3. `SignalContext._indicator_cache` produces identical ATR/Volatility results as unmemoized runs and resets on every bar.
  4. Full test suite passes: `uv run pytest`.

### 6.2. Performance Acceptance Thresholds
* **Benchmark Target:** 1-year walk-forward test (8 windows, 9 combinations) must execute in **$\le 5.0$ seconds** (down from baseline 22.18s / 12.68s warm), achieving a **$>60\%$ execution time reduction**.

---

## 7. Migration & Safety Plan

* **Database Migration:** None. All optimizations are purely in-memory and algorithmic.
* **Safety Verification:** Zero look-ahead bias leakage; `simulation_end_date` protections remain intact.
* **Deterministic Output:** Optimal parameters and Walk-Forward Efficiency (WFE) values must match baseline outputs with zero numerical drift.

---

## 8. Dependency Analysis

* **Internal Modules Affected:**
  * `src/backtest/walk_forward.py`
  * `src/backtest/optimizer.py`
  * `src/signals/models.py`
  * `src/signals/rules/`
  * `src/signals/regime_detector.py`
  * `src/portfolio/allocator.py`
* **External Dependencies:** No new dependencies required. Fully compatible with `optuna`, `scipy`, `numpy`, and `pydantic`.

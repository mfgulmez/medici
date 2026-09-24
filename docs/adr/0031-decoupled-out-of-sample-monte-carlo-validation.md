# 0031 - Decoupled Out-of-Sample Monte Carlo Validation and Walk-Forward Analysis

**Status**: Accepted  
**Date**: 2026-09-08  

## Context

In quantitative trading strategy development, evaluating robustness against curve-fitting and regime shifts relies on two primary methodologies:
1. **Walk-Forward Analysis (WFA)**: Partitioning historical data into rolling in-sample (IS) training and out-of-sample (OOS) testing windows to measure parameter stability and Walk-Forward Efficiency (WFE).
2. **Monte Carlo Validation**: Resampling trade sequences or return distributions (via Politis & Romano stationary block bootstrap) to evaluate luck, tail drawdowns, and Sharpe ratio confidence bounds.

A naive integration combines both by running $N = 1000$ Monte Carlo simulations inside every rolling fold of a walk-forward optimization study. In a standard walk-forward setup with 10 rolling windows and 50 candidate parameter sets, this naive nesting induces $10 \times 50 \times 1000 = 500,000$ full simulation runs. This causes severe computational bottlenecks, thread exhaustion, and memory bloat, without offering additional statistical power since intermediate training candidates are discarded once the optimal fold parameter is picked.

Issue #3 (`test(backtest): Walk-Forward Performance Benchmark & Out-of-Sample Monte Carlo Validation`) required validating walk-forward out-of-sample performance against Monte Carlo distributions.

## Decision

Following quantitative industry standards (Marcos López de Prado, *Advances in Financial Machine Learning*; Robert Pardo, *The Evaluation and Optimization of Trading Strategies*), we adopt a **Decoupled Out-of-Sample Resampling Architecture**:

1. **Inner-Loop In-Sample Bypass**:
   - `WalkForwardAnalyzer` executes rolling window optimization with `top_n=0` passed to `StrategyOptimizer`, bypassing intermediate in-sample Monte Carlo simulations on candidates that will not be deployed.
2. **Continuous OOS Concatenation**:
   - In each rolling test window, the selected optimal parameter is evaluated out-of-sample. Daily portfolio equity points are stitched chronologically into an aggregated out-of-sample snapshot series (`WalkForwardResult.combined_oos_snapshots`).
3. **Post-Hoc Aggregated Out-of-Sample Resampling**:
   - Rather than resimulating inside individual folds, statistical validation is performed post-hoc directly on the concatenated OOS equity curve. `MonteCarloValidator` (or stationary block bootstrap) processes the stitched OOS returns as a unified track record, generating empirical confidence intervals ($p$-value, Sharpe CI, Max DD CI) for true forward performance.
4. **Architectural Decoupling**:
   - `WalkForwardAnalyzer` and `MonteCarloValidator` maintain single-responsibility boundaries: WFA produces the out-of-sample realization; Monte Carlo validates the distributional stability of any realization.

## Consequences

### Positive
- **Algorithmic Efficiency**: Reduces walk-forward test suite runtime from minutes/hours to $<5$ seconds uninstrumented ($<30$ seconds under full coverage tracing).
- **Statistical Fidelity**: The stitched OOS equity curve represents a single continuous trading trajectory, providing a realistic, non-overfit historical sample for stationary block bootstrap.
- **Modularity**: Preserves clean boundaries in `src/backtest/` where optimization, walk-forward analysis, and statistical validation are composable primitives.

### Trade-offs & Mitigations
- **Fold-Level Variance Masking**: Aggregating OOS folds into a single curve may mask high variance in individual 1-month test folds.
  - *Mitigation*: `WalkForwardWindow` retains individual `test_return_pct`, `train_return_pct`, and `wfe` per window, allowing the UI and reports to display per-window distribution heatmaps alongside the aggregated Monte Carlo confidence intervals.

# ADR 0025: Stationary Block Bootstrap, Directional Movement Integrity, and High-Water-Mark Trailing Stops

**Status**: Accepted  
**Date**: 2026-09-04  
**Context**: Institutional audit of mathematical integrity and statistical validation models.

---

## 1. Context

In `analysis_results.md`, audit findings revealed three critical mathematical and statistical approximations that compromise quantitative validity:
1. **Gap A6 (IID Bootstrap)**: `MonteCarloValidator.bootstrap_returns()` sampled daily returns uniformly with replacement, destroying serial correlation, GARCH volatility clustering, and lead-lag dependencies. This caused severe underestimation of tail Value at Risk (VaR) and drawdown duration.
2. **Gap A10 (ADX Math)**: `TechnicalIndicators.adx()` computed $+DI$ and $-DI$ using close-to-close price deltas instead of J. Welles Wilder's true directional movement ($+DM$, $-DM$) based on High/Low arrays.
3. **Gap A11 (Trailing Stop Anchor)**: `TrailingStopLossRule` calculated stops relative to `cost_basis` rather than `peak_price`, leaving runner positions exposed to profit round-tripping.

---

## 2. Decisions

### D1: Politis & Romano (1994) Stationary Block Bootstrap (SBB)
- `MonteCarloValidator.bootstrap_returns()` shall replace uniform IID sampling with the **Stationary Block Bootstrap** algorithm.
- Block lengths shall follow a geometric distribution with mean block length parameter:
  $$L = \max\left(5, \left\lfloor N^{1/3} \right\rfloor\right)$$
- Indices shall wrap cyclically ($t \pmod N$) to eliminate boundary bias while preserving time-series stationarity, autocorrelation of returns, and volatility clustering.

### D2: Welles Wilder Directional Movement Integrity
- `TechnicalIndicators.adx()` shall require explicit `highs: list[float]` and `lows: list[float]` arrays.
- True directional movement shall be computed strictly per Wilder:
  $$+DM_t = (H_t - H_{t-1}) \quad \text{if } (H_t - H_{t-1}) > (L_{t-1} - L_t) \text{ and } (H_t - H_{t-1}) > 0, \text{ else } 0$$
  $$-DM_t = (L_{t-1} - L_t) \quad \text{if } (L_{t-1} - L_t) > (H_t - H_{t-1}) \text{ and } (L_{t-1} - L_t) > 0, \text{ else } 0$$
- If High/Low series are missing, the method shall fail fast by raising a `ValidationError` rather than emitting mathematically corrupted indicator values.

### D3: High-Water-Mark (HWM) Ratchet Trailing Stops
- `TrailingStopLossRule` shall track the position's `peak_price` (highest price achieved since entry).
- The stop loss shall enforce **Monotonic Ratchet Invariance**: the stop threshold can only increase, never decrease:
  $$\text{Stop}_t = \max\left(\text{Stop}_{t-1}, \, \text{Peak}_t - \max(\text{ATR Multiplier} \times \text{ATR}_t, \, \text{Fixed Pct} \times \text{Peak}_t)\right)$$
- This harmonizes `SignalEngine` exit logic with `RiskManager.evaluate_exit_guardrails()`.

---

## 3. Consequences

### Positive
- Monte Carlo confidence intervals and VaR projections reflect true tail risk and multi-day drawdown clustering in BIST.
- ADX trend strength readings become mathematically accurate and conformant with Wilder's specification.
- Eliminates profit round-tripping on winning trades, significantly improving strategy Profit Factor and Calmar Ratio.

### Negative / Trade-offs
- Stationary Block Bootstrap requires slightly more computation than naïve sampling ($O(N)$ with geometric random variate generation).
- Data loader pipelines must ensure high and low price series are populated for all assets utilizing ADX rules.

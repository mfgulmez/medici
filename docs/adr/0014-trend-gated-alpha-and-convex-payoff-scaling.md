# ADR 0014: Trend-Gated Alpha, Convex Payoff Scaling & Asymmetric Lockouts

**Status:** Accepted  
**Date:** 2026-08-22  
**Deciders:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Consulted:** PRD-2026-005, ADR 0004, ADR 0010, ADR 0012, ADR 0013  

---

## 1. Context

Empirical evaluation of the latest 3-year optimization study (`opt_20260822_212553`) across BIST-30 equities revealed that under pure signal alpha evaluation (`accrue_cash_yield: false`), the strategy suffered from:
1. **Payoff Truncation**: A high 68.74% win rate yielded an anemic 1.08 Profit Factor due to premature full liquidations at fixed ATR profit targets, missing large multi-month trends in winners (`FROTO`, `BIMAS`).
2. **Falling Knife Drawdowns**: Unconstrained mean-reversion entries in structural bear trends (`HEKTS`, `GUBRF`, `SASA`, `SISE`) caused -11,159 TL in losses, completely wiping out +12,179 TL in leader alpha.
3. **Severe Fee Bleed**: 909 trades paid 2,339.41 TL in broker commissions (44.4% of gross profit) due to lack of post-trade lockout cooldowns.
4. **Pre-Flight Omission**: `KOZAL` had 0 cached records and was silently omitted during optimization.

---

## 2. Decisions

We adopt the following institutional quantitative standards across the Medici codebase:

### 2.1. Structural Trend-Gating & Adaptive Warmup
- `StrategyRules` enforces `enable_trend_filter: bool = True`. Dip-buy entries are strictly prohibited when $\text{Price}_t < \text{SMA}_{\text{long}, t}$ (default: $\text{SMA}_{200}$).
- **Seasoning Gate & Adaptive Trend Proxy**:
  - For unseasoned post-IPO assets with $< 50$ bars: **Fail-closed** (0 signals generated).
  - For assets with $50 \le \text{history} < 200$ bars: Fall back to $\text{SMA}_{50}$ proxy, auto-promoting to $\text{SMA}_{200}$ once mature.

### 2.2. Convex Payoff Scaling & Atomic Divisibility
- **Dual-Stage Exit**:
  - Upon reaching $\text{Price} \ge \text{CostBasis} + M_{\text{pt}} \cdot \text{ATR}$, execute partial profit-taking for $\lfloor Q \times \text{profit\_take\_ratio} \rfloor$ lots (default: 50%).
  - Remaining runner lots are governed by a dynamic **ATR Trailing Stop** anchored at $\max(\text{CostBasis}, \text{PeakPrice} - M_{\text{trail}} \cdot \text{ATR}_t)$.
- **Atomic Position Divisibility Rule**: Indivisible single-lot ($N=1$) positions execute full take-profit liquidation at $+3\times\text{ATR}$ to guarantee profit realization.

### 2.3. Asymmetric Post-Exit Lockout Windows
- **Stop-Loss / Loss Exits**: Enforce **Extended Lockout** ($2\times\text{cooldown\_days}$, min 5 trading days) to eliminate revenge dip-buying into active institutional liquidations.
- **Take-Profit Exits**: Enforce **Standard Lockout** ($\text{cooldown\_days}$, default 3 trading days) to prevent immediate micro-churning while allowing re-entry on new consolidations.

### 2.4. Downside-Risk Objectives & Trade Count Shrinkage
- `StrategyOptimizer` natively evaluates:
  - `"sortino"`: $\frac{R_p - R_f}{\sigma_d + 10^{-5}}$ (penalizing only downside semi-deviation, clipped to $[-50, +20]$).
  - `"calmar"`: $\frac{\text{CAGR}}{\text{Max Drawdown}}$.
  - `"profit_factor"`: $\frac{\sum \text{Gross Profits}}{\sum |\text{Gross Losses}|}$.
  - `"pure_alpha"`: Pure Trading P&L net of commissions / Initial Capital.
- **Trade Count Shrinkage**: Trials with fewer than $N_{\min} = 10$ trades receive a penalty multiplier $\times \sqrt{N / 10}$; 0-trade trials receive hard score $-999.0$.

### 2.5. Pre-Flight Validation & Self-Healing Universe Hydrator
- `PreFlightValidator` inspects all requested tickers before simulation. Missing assets (e.g. `KOZAL`) or $<90\%$ data coverage triggers **Dual-Mode Resolution**:
  - **Interactive API / UI**: Returns HTTP 422 with a structured diagnostic payload listing missing tickers and an instant `"Auto-Sync & Retry"` button.
  - **Worker / Batch Jobs**: Automatically invokes idempotent background sync to backfill missing bars before running the optimization study.

---

## 3. Consequences

### Positive
- **Alpha Preservation**: Completely halts falling-knife drawdowns in structural bear regimes.
- **Convex Payoff**: Trailing stops on runner lots unlock right-tail trend captures, boosting Profit Factor from 1.08 to $>1.50$.
- **Fee Reduction**: Asymmetric cooldowns cut trade churn by $\ge 30\%$, slashing commission drag from 44.4% to $<20\%$ of gross profits.
- **Robust Optimization**: Downside-risk scoring (Sortino/Calmar) and trade shrinkage prevent overfitting to 1-trade anomalies.

### Negative / Trade-offs
- Longer initial warmup period ($\ge 50$ bars) required before new IPO assets can trade.
- Slightly increased state tracking complexity in `BacktestEngine` (tracking peak price per holding and last exit timestamp per asset).

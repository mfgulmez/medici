# ADR 0010: Cash Overlay Attribution and Dynamic Cash Sweep Indexing

**Status**: Accepted  
**Date**: 2026-08-20  
**Context**: Disentangling pure algorithmic signal alpha from unallocated overnight cash yields, and standardizing macro interest rate modeling in backtesting.

---

## 1. Context

In earlier backtests, setting `accrue_cash_yield = True` with a static 40% p.a. interest rate generated up to 34% of total nominal returns purely from unallocated cash balances. This masked strategy alpha and presented an unrealistic rate environment (since Turkish central bank rates ranged from 8.5% in early 2023 to 50% in 2024–2026).

---

## 2. Decisions

### D1: Pure Alpha Default (`accrue_cash_yield = False`)
* **Decision:** All default backtest configurations will set `accrue_cash_yield = False`. Strategy quality, win rates, and base Sharpe ratios will evaluate trading signals without passive cash interest.

### D2: Dynamic TCMB Policy Rate Indexing
* **Decision:** When cash sweeping is explicitly enabled (`accrue_cash_yield = True`), the engine queries the historical TCMB 1-week repo rate time-series from `HistoricalDataLoader` on each simulated date, applying an effective net haircut ($R_{\text{eff}} = 0.85 \times R_{\text{policy}}$) to simulate money market fund management fees and tax withholding.

### D3: Dual-Track Daily Equity Curve Persistence
* **Decision:** `BacktestResult` models and snapshots maintain two parallel daily equity series:
  1. `pure_trading_nav_series`: Reflects only initial capital $\pm$ realized/unrealized trading P&L.
  2. `total_swept_nav_series`: Reflects total portfolio wealth including overnight interest accruals.
  3. Metrics engine reports distinct Sharpe/Sortino ratios for both tracks.

---

## 3. Consequences

- **Positive:**
  - Provides institutional-grade performance attribution compliant with GIPS standards.
  - Eliminates false impressions of algorithmic alpha caused by high interest rate macro regimes.
  - Accurately models the changing historical Turkish interest rate cycle across 2023–2026.
- **Negative:**
  - Requires `HistoricalDataLoader` to preload and align historical macro policy rates during data ingestion.

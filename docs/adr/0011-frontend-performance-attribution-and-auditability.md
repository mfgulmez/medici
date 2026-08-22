# ADR 0011: Frontend Performance Attribution, Tax Drag & Trade Auditability

**Status:** Accepted  
**Date:** 2026-08-20  
**Context:** [PRD: Backtest Frontend Attribution](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/backtest-frontend-attribution-and-auditability-prd.md), [Spec: Backtest Frontend Attribution](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/backtest-frontend-attribution-and-auditability-spec.md)  
**Deciders:** Core Engineering Team, Medici Quantitative Lead  

---

## 1. Context

Following the backend hardening of Medici's multi-asset backtest engine (ADRs 0008, 0009, 0010), the simulation core produces GIPS-compliant performance attribution (Pure Trading Alpha vs Cash Sweep Overlay), Stopaj withholding tax tracking, bounded settlement dates ($T+0 \le \text{Valör} \le T+5$), and adaptive stop-loss classifications.

However, the presentation layer (`src/dashboard-client`) and API bridge (`src/services/backtest.py`) lacked the capability to expose these granular metrics, leading to:
1. Aggregate return masking (inability to distinguish strategy alpha from 40%+ uninvested repo yield).
2. Omission of tax drag and Stopaj monetary deductions.
3. Lack of Valör settlement timeline clarity in trade logs.
4. Ambiguity regarding whether an exit was triggered by a risk manager trailing stop or routine target rebalance.

---

## 2. Decisions

### Decision 1: GIPS 2020 Dual-Track Attribution Presentation
- **Backend API:** `src/services/backtest.py` exports `pure_trading_return_pct`, `cash_yield_return_pct`, `pure_trading_sharpe`, `total_stopaj_paid`, `total_commissions_paid`, and `tax_drag_pct`.
- **Form Defaults:** `BacktestForm.jsx` sets `accrue_cash_yield = false` by default, evaluating pure signal alpha unless the user explicitly enables cash repo overlay.
- **KPI Grid:** `StandardResults.jsx` displays a dedicated attribution row clearly decomposing:
  $$\text{Toplam Nominal Getiri} = \text{Strateji Alfası (Pure Trading)} + \text{Net Nakit / Finansman Neması}$$
- **Financing Drag:** When margin/leverage is active with net negative interest, the cash overlay card dynamically reflects net financing drag.

### Decision 2: Tax Drag Accounting & Scannability
- **Tax Drag Calculation:** $\text{Tax Drag} = \frac{\text{Stopaj}}{\text{Gross Profit}} \times 100\%$. If $\text{Gross Profit} \le 0$, Tax Drag is displayed as `N/A` with total monetary Stopaj displayed in Liras (`₺X.XX`).
- **Trade Table Display:** Tax-exempt assets (0% Stopaj on BIST equities and equity-intensive funds) render a clean muted dash (`-`) with a tooltip `0% (Hisse Muafiyeti)` to maintain table readability. Taxable funds display the exact Lira deduction.

### Decision 3: FIX-Standard Settlement Timelines & Exit Badges
- **Valör Accounting:** Trade history renders the concrete settlement date alongside relative lag badges: `T+0` (emerald), `T+1` (slate), `T+2` (slate), `T+3` (amber).
- **Risk Exit Badges:** Exits initiated by the Risk Manager render explicit visual badges (`İzsüren Stop %3.5` or `ATR Stop`) distinguishing risk mitigation from routine rebalances.
- **Dynamic Lot Formatting:** Quantities render with whole integers for BIST equities and up to 4–6 decimal places for TEFAS fund fractions.

---

## 3. Consequences

### Positive
- **Institutional Compliance:** Complies with GIPS 2020 and CFA Institute standards for performance attribution.
- **Complete Transparency:** Eliminates confusion over whether high nominal returns are driven by signal alpha or uninvested cash interest.
- **Audit-Ready Trade Logs:** Users can trace exact cash settlement dates and tax deductions for institutional reconciliation.

### Neutral / Trade-offs
- **Payload Size:** Slightly increases API response JSON size by ~2KB per 200 trades (negligible over HTTP).
- **Backward Compatibility:** Components must handle legacy backtest records using safe nullish coalescing operators (`?? 0`).

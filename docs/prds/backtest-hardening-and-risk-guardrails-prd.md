# PRD: Backtest Engine Hardening, Corporate Action Integrity, and Risk Guardrails

**Document ID:** `PRD-2026-001`  
**Status:** In Review  
**Target Release:** Medici v2.4  
**Author:** AI Pair Programmer / Medici Architecture Team  
**Date:** 2026-08-20  

---

## 1. Problem Statement

Analysis of the 2023–2026 multi-asset historical backtest (`bt_20260820_132653_20252026-grid-25_sr-0.61.json`) exposed critical structural, execution, and risk management deficiencies:

1. **Portfolio Inventory Desynchronization on Corporate Actions (Fund Splits):**
   When TEFAS funds undergo unit subdivisions (e.g., `TI3` 10,000:1 split on `2025-01-20`), the data loader provides split-adjusted pricing for technical indicators, but the portfolio execution engine (`MockOEMS` / `PortfolioTracker`) fails to scale open holding quantities. Selling post-split shares against unadjusted inventory created persistent **negative/oversold balances (-1,981.47 units)** and corrupted FIFO cost basis accounting.
2. **Settlement Date Integrity Failures:**
   A calendar/simulation anomaly produced a 365-day settlement lag on `TIV` (`2025-06-26` trade settling on `2026-06-26`), locking 33,198.10 TRY in pending settlement for an entire year.
3. **Cash Yield & Alpha Masking:**
   The backtest compounded a flat 40% p.a. static overnight cash yield, generating ~76,500 TRY (34.2% of total portfolio gains) from idle cash rather than trading alpha, obscuring the true performance of the underlying signal engine.
4. **Unhedged Asymmetric Fat-Tail Losses:**
   Despite an 82% win rate, the strategy suffered an adverse Win/Loss ratio (0.48), where unmanaged catastrophic drawdowns in high-beta variable funds (`TI3`: -3,161 TRY, `TCD`: -2,635 TRY, `IPB`: -1,864 TRY) destroyed 15.5% of total realized profit in just 3 trades.
5. **Tax Inefficiency:**
   Stopaj (withholding tax) consumed 5,317.89 TRY (9.54% of gross profit), almost exclusively due to 10% tax on variable funds (`TCD`, `IPB`, `TI3`), while 0% tax *Hisse Senedi Yoğun Fonlar* (`TIE`, `MAC`, `YAS`) delivered tax-exempt alpha.
6. **Equity Universe Starvation:**
   BIST equities dropped out of the portfolio after July 2023 due to rigid static volatility filters, unintentionally converting a multi-asset strategy into a pure TEFAS fund/FX rotation system.

---

## 2. Goals and Non-Goals

### Goals
* **G1 (Split Integrity):** Implement a zero-cash corporate action handler in `PortfolioTracker` and `MockOEMS` that automatically multiplies open holding quantities and divides unit cost basis ($Q_{new} = Q_{old} \times F, C_{new} = C_{old} / F$) upon reaching effective split dates.
* **G2 (Settlement Sanity Enforcer):** Validate settlement dates at order creation, ensuring $\text{TradeDate} \le \text{SettlementDate} \le \text{TradeDate} + \text{MaxValorDays}$ (maximum 5 business days for Turkish markets).
* **G3 (Dual-Track Return Attribution):** Separate reported returns into:
  1. *Pure Signal Alpha* (Trading P&L without idle cash interest).
  2. *Cash-Swept Portfolio Return* (Modeling explicit Money Market Fund / Repo sweeps).
* **G4 (Taxonomy-Adaptive Stop-Loss Guardrails):** Enforce dynamic ATR-based and percentage trailing stop-losses on high-beta TEFAS variable funds to cap single-trade losses at $\le 1.5 \times \text{Average Win}$.
* **G5 (Tax-Aware Allocation Engine):** Preference 0% Stopaj equity umbrella funds (*Hisse Senedi Yoğun Fonlar*) over 10% taxable variable funds when risk-adjusted metrics are within a configurable tolerance ($\pm 5\%$).
* **G6 (Adaptive Universe Re-engagement):** Introduce adaptive volatility-normalized thresholding so BIST equities maintain eligibility during high-volatility macro regimes.

### Non-Goals
* Intraday tick-by-tick order book matching (Medici operates on daily EOD bars and TEFAS forward pricing / *valör* schedules).
* Automated live tax filing or bespoke off-exchange corporate action reconciliation.
* Margin lending and leveraged short selling for retail tiers.

---

## 3. User Stories / Use Cases

| ID | Persona | Story | Value |
| :--- | :--- | :--- | :--- |
| **US-1** | Quantitative Analyst | As a quant, I want corporate actions (like fund splits) to adjust both price history and portfolio share inventory simultaneously so that backtests never produce oversold positions or distorted cost bases. | Ensures mathematical accuracy and prevents false trade execution errors. |
| **US-2** | Retail Investor | As an investor, I want to see pure trading returns separated from cash interest yield so I know exactly how much value the algorithmic signals generated versus passive cash parking. | Eliminates false expectations of alpha and provides transparent performance attribution. |
| **US-3** | Risk Manager | As a risk manager, I want high-beta TEFAS variable funds to trigger trailing stop-losses during market corrections so that single-trade tail losses do not erase months of accumulated profit. | Protects portfolio capital and increases strategy profit factor from 2.2 to >3.5. |
| **US-4** | Tax-Conscious Trader | As a Turkish tax resident, I want the portfolio optimizer to prioritize 0% Stopaj equity funds over 10% taxable funds when expected returns are comparable. | Legally reclaims 8–10% of gross returns from withholding tax drag. |

---

## 4. Technical Requirements & Specifications

### 4.1. Dual-Layer Corporate Action Multiplier

```mermaid
sequenceDiagram
    participant Engine as Backtest Engine
    participant Loader as HistoricalDataLoader
    participant OEMS as MockOEMS
    participant Tracker as PortfolioTracker

    Engine->>Loader: get_price(date, asset)
    Engine->>Loader: check_corporate_actions(date)
    alt Corporate Action (Split) on Date
        Loader-->>Engine: SplitEvent(asset='TI3', factor=10000.0)
        Engine->>Tracker: apply_corporate_action('TI3', factor=10000.0)
        Tracker->>Tracker: Q = Q * 10000.0, CostBasis = CostBasis / 10000.0
        Note over Tracker: Inventory synchronized with nominal prices
    end
    Engine->>OEMS: process_signals_and_orders(date)
```

1. `HistoricalDataLoader` maintains `KNOWN_FUND_SPLITS` and automatic step-function drop detection.
2. In `src/backtest/simulator.py`, at the start of each simulated day $T$:
   ```python
   for asset_code, split_events in corporate_action_registry.items():
       for split_date, factor in split_events:
           if current_date == split_date:
               tracker.adjust_split(asset_code, factor)
   ```
3. `PortfolioTracker.adjust_split(asset_code, factor)` updates:
   $$\text{holding.quantity} \leftarrow \text{holding.quantity} \times \text{factor}$$
   $$\text{holding.cost\_basis} \leftarrow \text{holding.cost\_basis} / \text{factor}$$

### 4.2. Settlement Date Validation Enforcer
* In `MockOEMS.calculate_settlement_date(trade_date, asset_code)`:
  * Maximum forward settlement is capped at $\text{TradeDate} + 5$ business days.
  * Explicit assertion: $\text{SettlementDate} \ge \text{TradeDate}$ and $\text{SettlementDate.year} \le \text{TradeDate.year} + 1$.
  * Prevents inadvertent calendar overflow bugs (such as `2025-06-26` settling in `2026`).

### 4.3. Pure Alpha vs. Cash Yield Decomposition
* Backtest result schemas (`BacktestResult` in `src/backtest/models.py`) must report three distinct return tracks:
  1. `nominal_total_return_pct`: Total NAV growth including uninvested cash interest.
  2. `pure_trading_return_pct`: $\frac{\text{Total Realized Trading P\&L} + \text{Open Position MTM Gains}}{\text{Initial Capital}} \times 100$.
  3. `cash_yield_return_pct`: Compounded return from overnight cash sweeps.
* Metrics calculation (`src/backtest/metrics.py`) must calculate Sharpe and Sortino on both **Total NAV** and **Pure Trading P&L**.

### 4.4. Adaptive Tail-Risk Guardrails (TEFAS & BIST Stop-Loss)
* `src/signals/risk_manager.py` will introduce an asset-class aware exit monitor:
  * **Direct BIST Equities:** Hard stop at $\min(2.0 \times \text{ATR}_{14}, 5.0\%)$.
  * **Variable/Tech TEFAS Funds (`TI3`, `TCD`, `IPB`):** Trailing stop-loss triggered if unit price drops $> 3.5\%$ from entry or trailing peak.
  * **Equity Umbrella Funds (`TIE`, `MAC`, `YAS`):** Stop triggered on cross below 20-day EMA.

### 4.5. Tax-Efficiency Filter
* Incorporate tax-drag awareness into portfolio allocation weights:
  $$\text{Expected Net Return} = \text{Expected Gross Return} \times (1 - \text{StopajRate})$$
  Where $\text{StopajRate} = 0.0$ for BIST equities and *Hisse Senedi Yoğun Fonlar*, $0.10$ for Variable/Money Market funds, and $0.002$ for FX/Gold.

---

## 5. Acceptance Criteria

| Criteria ID | Requirement | Verification Method |
| :--- | :--- | :--- |
| **AC-1** | `TI3` split on `2025-01-20` executes without generating negative inventory or oversold warnings. | Unit test in `tests/test_fund_splits.py` verifying inventory count and FIFO cost basis across split date. |
| **AC-2** | All settlement dates in trade logs satisfy $\text{TradeDate} \le \text{SettlementDate} \le \text{TradeDate} + 5\text{ business days}$. | Assertion test across all 861 historical trade records. |
| **AC-3** | Backtest reports show explicit breakdown of Pure Trading P&L vs. Cash Sweep Yield. | Backtest JSON schema verification in `tests/test_backtest_metrics.py`. |
| **AC-4** | Single-trade loss on variable funds (`TI3`, `TCD`, `IPB`) never exceeds $4.0\%$ or $1.5 \times \text{Average Win}$. | Backtest regression test on 2023–2026 data demonstrating profit factor $> 3.0$. |
| **AC-5** | CSV export outputs sanitized, uncorrupted numerical cells with uniform 2-decimal formatting for currency and 6-decimal for fund units. | Verification against CWE-1236 test suite in `tests/test_csv_export.py`. |

---

## 6. Technical Constraints & Medici Stack Compliance

* **Runtime:** Python 3.11+, strict type annotations (`typing.Any` disallowed in core math routines).
* **Storage & Persistence:** SQLite via `src/persistence/` with WAL mode and `sqlite_retry` resilience.
* **Architecture:** Adheres to Medici clean architecture boundaries (`src/backtest/`, `src/portfolio/`, `src/signals/`, `src/core/`).
* **Financial Calculations:** All monetary, quantity, and cost basis calculations MUST use `decimal.Decimal` with explicit quantization (zero floating-point math for ledger states).

---

## 7. Dependencies

* `src/backtest/simulator.py` (OEMS and daily simulation loop)
* `src/backtest/data_loader.py` (Historical data and split registry)
* `src/backtest/models.py` (Pydantic schema definitions)
* `src/portfolio/tracker.py` (Holding state and inventory management)
* `src/signals/risk_manager.py` (Stop-loss and exit signal generation)
* `src/dashboard-client/` (Frontend rendering of dual-track return metrics)

---

## 8. Security & Financial Integrity

* **CWE-1236 (Formula Injection):** CSV exports must sanitize text cells without prepending single quotes to valid negative financial numbers.
* **Look-Ahead Bias Prevention:** `simulation_end_date` must remain strictly enforced across all price lookups, forward fills, and macro data queries.
* **Deterministic Execution:** Simulation results must be 100% reproducible given identical dataset hashes and configuration parameters.

---

## 9. Performance Requirements

* Full 4-year multi-asset backtest (1,000+ days, 15+ assets, 800+ trades) must complete in **$< 4.5\text{ seconds}$** on single-core CPU.
* In-memory memory footprint during backtest must remain **$< 120\text{ MB}$**.

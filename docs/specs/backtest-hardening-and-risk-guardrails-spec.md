# Engineering Specification: Backtest Engine Hardening, Corporate Action Integrity & Risk Guardrails

**Document Version**: 1.1.0  
**Status**: Ready for Implementation  
**Related PRD**: [PRD-2026-001](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/backtest-hardening-and-risk-guardrails-prd.md)  
**Related ADRs**: [ADR 0008](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0008-corporate-action-execution-and-settlement-integrity.md), [ADR 0009](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0009-tefas-forward-pricing-and-stop-loss-gap-slippage.md), [ADR 0010](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0010-cash-overlay-attribution-and-dynamic-sweep-indexing.md), [ADR 0006](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0006-backtest-data-hygiene-and-execution-integrity.md), [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md)  
**Date**: 2026-08-20  

---

## 1. Technical Problem Statement

Medici's backtest engine and multi-asset strategy validation layer exhibit six critical engineering and risk modeling discrepancies:

1. **Portfolio Ledger Split Desynchronization (`src/backtest/simulator.py` & `src/portfolio/tracker.py`):**
   * While `HistoricalDataLoader.get_adjusted_price()` was implemented for technical indicator smoothness, `PortfolioTracker` and `MockOEMS` never mutate holding quantities on effective split dates (e.g. `TI3` 10,000:1 subdivision on `2025-01-20`).
   * When post-split orders execute (e.g. selling 1,981.67 shares against 0.198 pre-split units), the inventory goes negative ($-1,981.47\text{ units}$), corrupting FIFO cost basis and portfolio valuation for the rest of the simulation.

2. **Settlement Date Year Overflow / Calendar Desynchronization:**
   * In `MockOEMS`, holiday and weekend arithmetic without year-bound guards allowed typos (e.g., `2025-06-26` settling on `2026-06-26`) to lock $33,198.10\text{ TRY}$ in pending settlement cash for 365 days.

3. **Cash Yield vs Trading Alpha Masking (`src/backtest/models.py` & `src/backtest/metrics.py`):**
   * Backtest configs compounding `cash_yield_annual_rate = 0.40` mix passive overnight cash interest ($\sim 76,500\text{ TRY}$) directly into total strategy returns, hiding whether trading signals actually outperform buy-and-hold or money market yield.

4. **Negative Asymmetric Tail Risk on High-Beta TEFAS Funds:**
   * Variable funds (`TI3`, `TCD`, `IPB`) lack automated stop-loss protection, resulting in single-trade losses exceeding $-3,100\text{ TRY}$ and pulling the strategy's Win/Loss ratio down to $0.48$.

5. **Tax Inefficiency on High-Turnover Allocations:**
   * The portfolio allocation module does not account for the $10\%$ Stopaj withholding tax on variable funds versus the $0\%$ Stopaj on *Hisse Senedi Yoğun Fonlar* (`TIE`, `MAC`, `YAS`), creating a $9.5\%$ post-tax return drag.

6. **Rigid Volatility Bounds Starving BIST Equities:**
   * Static ATR/volatility filters drop single BIST equities from the allocation universe during high-volatility regimes without adaptive normalization.

---

## 2. Proposed Architecture Changes

```
+----------------------------------------------------------------------------------------------------+
|                                    src/backtest/data_loader.py                                     |
|                                        HistoricalDataLoader                                        |
|   - Corporate Action Registry (KNOWN_FUND_SPLITS)                                                  |
|   - get_split_events(current_date) -> list[CorporateAction]                                       |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   v
+----------------------------------------------------------------------------------------------------+
|                                     src/backtest/simulator.py                                      |
|                                             MockOEMS                                               |
|   - Daily Step Loop:                                                                               |
|       1. Process Settlement Credits (with 5-day sanity cap)                                        |
|       2. Trigger Corporate Actions: Tracker.apply_split(asset, factor)                             |
|       3. Risk Guardrail Evaluation: Trigger ATR/Trailing Stops on TI3, TCD, IPB                    |
|       4. Order Execution & Lot Sizing                                                              |
|       5. Track Dual Return Components: Trading P&L vs Overnight Cash Sweep Yield                   |
+--------------------+----------------------------------------------------+--------------------------+
                     |                                                    |
                     v                                                    v
+------------------------------------+   +-----------------------------------------------------------+
|     src/portfolio/tracker.py       |   |                 src/signals/risk_manager.py               |
|         PortfolioTracker           |   |                        RiskManager                        |
|   - apply_split(asset, factor):    |   |   - evaluate_stop_loss(asset_code, current_price, holding)  |
|       holding.quantity *= factor   |   |       - BIST Equities: min(2.0 * ATR, 5.0%)               |
|       holding.cost_basis /= factor |   |       - Variable TEFAS: Trailing 3.5% from peak           |
|       inventory_lots adjusted      |   |       - Equity Funds: 20-day EMA breakdown                |
+------------------------------------+   +-----------------------------------------------------------+
                     |                                                    |
                     +--------------------+-------------------------------+
                                          |
                                          v
+----------------------------------------------------------------------------------------------------+
|                                     src/backtest/metrics.py                                        |
|   - Performance Attribution Decomposition:                                                         |
|       - nominal_total_return_pct (Full NAV)                                                        |
|       - pure_trading_return_pct (Realized + Unrealized Trading P&L / Initial Capital)              |
|       - cash_yield_return_pct (Overnight Money Market Accrual)                                     |
|       - tax_efficiency_ratio (Net Realized / Gross Realized)                                       |
|       - Dual Sharpe: Sharpe_NAV vs Sharpe_PureTrading                                              |
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Interface & Data Model Definitions

### 3.1. Corporate Action Model & Ledger Integration (`src/core/models.py`)

```python
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class CorporateActionType(str, Enum):
    SPLIT = "SPLIT"
    REVERSE_SPLIT = "REVERSE_SPLIT"
    DIVIDEND = "DIVIDEND"


@dataclass
class CorporateAction:
    asset_code: str
    effective_date: date
    action_type: CorporateActionType
    factor: Decimal  # e.g., Decimal("10000.0") for 10,000:1 subdivision
    notes: str = ""
```

### 3.2. Portfolio Tracker Split Handler (`src/portfolio/tracker.py`)

```python
class PortfolioTracker:
    # Existing methods...

    def apply_split(self, asset_code: str, factor: Decimal) -> bool:
        """
        Adjusts holding quantity and unit cost basis in response to a stock/fund split.
        Maintains total invested capital and resets FIFO lots to split-adjusted quantities.
        """
        if factor <= Decimal("0"):
            raise ValueError(f"Invalid split factor: {factor}")

        holding = self.get_holding(asset_code)
        if not holding or holding.quantity <= Decimal("0"):
            return False

        old_qty = holding.quantity
        old_cost = holding.cost_basis

        # Scale quantity and inverse-scale cost basis
        holding.quantity = (old_qty * factor).quantize(Decimal("0.000001"))
        holding.cost_basis = (old_cost / factor).quantize(Decimal("0.000001"))

        # Adjust FIFO lots if tracked
        if hasattr(holding, "lots") and holding.lots:
            for lot in holding.lots:
                lot.quantity = (lot.quantity * factor).quantize(Decimal("0.000001"))
                lot.price = (lot.price / factor).quantize(Decimal("0.000001"))

        logger.info(
            f"[CORPORATE_ACTION] {asset_code} Split {factor}:1 applied. "
            f"Quantity: {old_qty} -> {holding.quantity}, CostBasis: {old_cost} -> {holding.cost_basis}"
        )
        return True
```

### 3.3. Settlement Date Validation in OEMS (`src/backtest/simulator.py`)

```python
class MockOEMS:
    MAX_SETTLEMENT_BUSINESS_DAYS = 5

    def calculate_settlement_date(self, trade_date: date, asset_code: str) -> date:
        """
        Calculates settlement date based on asset taxonomy and strictly bounds it
        to prevent calendar overflow and multi-year lockup anomalies.
        """
        asset_type = _classify_asset(asset_code)

        if asset_type == AssetType.EQUITY:
            valor_days = 2  # T+2 for BIST equities
        elif asset_type in (AssetType.TEFAS_FUND, AssetType.FOREIGN_EQUITY):
            # Known fund valor rules (T+1 to T+3)
            valor_days = 3 if asset_code in ("TCD", "TI3", "AFA", "YAY") else 1
        elif asset_type in (AssetType.GOLD, AssetType.CURRENCY, AssetType.MONEY_MARKET):
            valor_days = 0  # Spot settlement
        else:
            valor_days = 1

        settlement_date = _add_business_days(trade_date, valor_days)

        # Sanity Bounds Check
        max_allowed_date = _add_business_days(
            trade_date, self.MAX_SETTLEMENT_BUSINESS_DAYS
        )
        if settlement_date > max_allowed_date or settlement_date < trade_date:
            logger.error(
                f"[SETTLEMENT_ERROR] Anomaly detected for {asset_code} on {trade_date}: "
                f"Computed {settlement_date}, clamping to max {max_allowed_date}"
            )
            settlement_date = max_allowed_date

        return settlement_date
```

### 3.4. Adaptive Risk Manager Stop-Loss (`src/signals/risk_manager.py`)

```python
@dataclass
class StopLossCheckResult:
    should_exit: bool
    exit_type: str  # "HARD_STOP", "TRAILING_STOP", "EMA_BREAKDOWN", "NONE"
    stop_price: Decimal
    current_loss_pct: float


class RiskManager:
    def evaluate_exit_guardrails(
        self,
        asset_code: str,
        current_price: Decimal,
        entry_price: Decimal,
        peak_price: Decimal,
        atr: Decimal | None = None,
    ) -> StopLossCheckResult:
        asset_type = _classify_asset(asset_code)
        
        # 1. Variable / Tech TEFAS Funds: 3.5% Trailing Stop from Peak
        if asset_code in ("TI3", "TCD", "IPB", "TTE"):
            if peak_price > Decimal("0"):
                drawdown_from_peak = float((peak_price - current_price) / peak_price)
                if drawdown_from_peak >= 0.035:
                    return StopLossCheckResult(
                        should_exit=True,
                        exit_type="TRAILING_STOP",
                        stop_price=peak_price * Decimal("0.965"),
                        current_loss_pct=drawdown_from_peak * 100,
                    )

        # 2. BIST Equities: Dynamic ATR or 5% Hard Stop
        elif asset_type == AssetType.EQUITY:
            loss_from_entry = float((entry_price - current_price) / entry_price)
            hard_limit = 0.05
            if atr and atr > Decimal("0"):
                atr_limit = float((2 * atr) / entry_price)
                hard_limit = min(hard_limit, atr_limit)
            if loss_from_entry >= hard_limit:
                return StopLossCheckResult(
                    should_exit=True,
                    exit_type="HARD_STOP",
                    stop_price=entry_price * Decimal(str(1 - hard_limit)),
                    current_loss_pct=loss_from_entry * 100,
                )

        return StopLossCheckResult(
            should_exit=False,
            exit_type="NONE",
            stop_price=Decimal("0"),
            current_loss_pct=0.0,
        )
```

### 3.5. Dual-Track Performance Metrics Schema (`src/backtest/models.py`)

```python
class BacktestResult(BaseModel):
    # Existing fields...
    final_value: Decimal
    total_return_pct: float  # Full NAV Total Return

    # New Performance Attribution Fields:
    pure_trading_return_pct: float = Field(
        ...,
        description="Return from realized and unrealized trading alpha excluding cash yield",
    )
    cash_yield_return_pct: float = Field(
        ..., description="Return generated by overnight unallocated cash sweep interest"
    )
    total_stopaj_paid: Decimal = Field(
        default=Decimal("0"), description="Total withholding tax paid across all trades"
    )
    total_commissions_paid: Decimal = Field(
        default=Decimal("0"), description="Total brokerage commissions paid"
    )
    tax_drag_pct: float = Field(
        default=0.0,
        description="Percentage of gross trading profits absorbed by Stopaj",
    )
    pure_trading_sharpe: float | None = Field(
        default=None,
        description="Sharpe ratio computed solely on trading P&L vs zero benchmark",
    )
```

---

## 4. Test Seams and Acceptance Criteria

### 4.1. Unit Testing Matrix (`tests/unit/`)
* `test_portfolio_tracker_apply_split`:
  * Verify `TI3` holding of `0.198167` shares at `1070.335 TL` converts on `2025-01-20` to `1981.67` shares at `0.1070335 TL`.
  * Ensure total holding value remains invariant ($212.10\text{ TL} \rightarrow 212.10\text{ TL}$).
* `test_oems_settlement_date_bounding`:
  * Pass simulated edge cases (leap years, holiday unions) and verify settlement dates never exceed $T+5$ business days.
* `test_risk_manager_trailing_stop`:
  * Feed price sequences dropping from $100 \rightarrow 105 \rightarrow 101.2$ to verify $3.5\%$ trailing stop triggers exit.

### 4.2. Integration & Regression Suite (`tests/integration/`)
* `test_full_backtest_ti3_no_oversell`:
  * Execute the complete 2023–2026 backtest.
  * Assert `min(holding.quantity) >= 0.0` for all assets at every daily snapshot.
* `test_dual_track_attribution_reconciliation`:
  * Assert:
    $$\text{Final NAV} = \text{Initial Capital} + \text{Realized P\&L} + \text{Open MTM Gain} + \text{Cash Yield} - \text{Stopaj} - \text{Commissions}$$

---

## 5. Migration & Deployment Plan

1. **Schema Migration:** No SQLite table schema changes are required (backtest results are stored as versioned JSON artifacts).
2. **Backwards Compatibility:** Existing backtest result JSON files without `pure_trading_return_pct` will default to `None` in `BacktestResultStore.load()`.
3. **Execution Safety:** The split handler will safely no-op if an asset has no open holdings on split dates.

---

## 6. Dependency & Compliance Analysis

* **Python Dependencies:** Standard library `decimal`, `datetime`, `math`, and existing `pydantic v2`.
* **Medici Module Boundaries:**
  * Clean isolation between `src/backtest` (simulation), `src/portfolio` (ledger), `src/signals` (exit rules), and `src/dashboard` (API).
* **Quality Standard:**
  * Strict typing verified via `mypy src/backtest src/portfolio src/signals`.
  * Formatting verified via `ruff check . && ruff format .`.
  * Unit test coverage threshold $> 70\%$.

# Engineering Specification: Backtest Data Hygiene, Corporate Actions & Execution Integrity

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0006](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0006-backtest-data-hygiene-and-execution-integrity.md), [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md)  
**Date**: 2026-08-20  

---

## 1. Technical Problem Statement

Medici's backtesting engine currently exhibits 4 critical data integrity and execution anomalies when validating multi-year investment strategies:

1. **Multi-Market Desynchronization & Bad Tick Inflation (`GLD`)**:
   - On US market holidays (e.g. Juneteenth, MLK Day, Thanksgiving), COMEX gold futures (`GC=F`) are closed while BIST and TCMB are open.
   - Missing ounce settlement values caused `HistoricalDataLoader` and cache stores to record corrupt sub-lira prices (~0.11 TL – 0.43 TL) for Gram Gold (`GLD`).
   - The simulator bought hundreds of thousands of units at 0.43 TL and sold them at 4,218.45 TL, producing **560M TL – 1.24B TL** in artificial profits and completely invalidating subsequent portfolio allocations.

2. **Unadjusted Corporate Actions & Fund Share Splits (`TI3`)**:
   - Mutual funds on TEFAS (e.g., `TI3` on 2025-01-20) underwent 10,000:1 share splits, causing nominal unit NAV to drop from 1,070.33 TL to 0.10885 TL overnight.
   - The lack of split adjustment caused existing positions to register a false -99.99% single-day loss, followed by multi-billion share purchases at 0.11 TL.

3. **Execution Modeling Unreality (Fractional BIST Shares & Micro-Dust Orders)**:
   - The rebalancer generates continuous fractional lot sizes (e.g., 0.21096 shares of `THYAO`), violating Borsa Istanbul's discrete 1-share lot rule.
   - Unconstrained weight rebalancing produces sub-kuruş micro-trades (e.g., 0.00008 shares for 0.012 TL) that would be swallowed by brokerage minimum commissions in live trading.

4. **CSV Export Formatting Corruption & Injection False Positives (CWE-1236)**:
   - `sanitize_csv_cell()` in `src/core/utils.py` prepends a single quote (`'`) to any string starting with `-`. Legitimate negative numbers (e.g. `pnl = -1002.42`) passed as strings are corrupted into `'-1002.42`.
   - Raw `Decimal` serialization without explicit fixed-point formatting outputs `0E-18` scientific notation and unquantized 28-digit floats.

---

## 2. Proposed Architecture Changes

```
+-----------------------------------------------------------------------------------+
|                            External Market Feeds                                  |
|         Yahoo Finance (GC=F)                 TCMB / Yahoo (USD/TRY)               |
+--------------------------+-----------------------------+--------------------------+
                           |                             |
                           +--------------+--------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                        src/market/adapters/gold_adapter.py                        |
|                                     GoldAdapter                                   |
|   - Component-Level Forward Fill across Date Union (Ounce_t-1 x USDTRY_t)         |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                          src/backtest/data_loader.py                              |
|                             HistoricalDataLoader                                  |
|   - Bad Tick Ingestion Filter (Reject >25% BIST, >80% FX/Gold drops without split)|
|   - Corporate Action / Split Registry (e.g. TI3 10,000:1 on 2025-01-20)           |
|   - Dual-Layer Price Export: P_adjusted (for Signals) vs P_nominal (for Ledger)   |
+--------------------+------------------------------------+-------------------------+
                     |                                    |
                     v                                    v
+------------------------------------+   +------------------------------------------+
|       src/signals/engine.py        |   |       src/backtest/simulator.py          |
|           SignalEngine             |   |                 MockOEMS                 |
|   - Consumes P_adjusted series     |   |   - Executes on P_nominal                |
|   - Continuous Technical Indicators|   |   - Corporate Action Event on T_split    |
|     (RSI, MA, Bollinger Bands)     |   |     (Qty x Factor, CostBasis / Factor)   |
+------------------------------------+   |   - Discrete Lot Sizing (BIST floor=1)   |
                                         |   - Rebalance Deadband & Dust Sweep      |
                                         +--------------------+---------------------+
                                                              |
                                                              v
+-----------------------------------------------------------------------------------+
|                   src/dashboard/routes/backtest.py & utils.py                     |
|                                export_trades_csv                                  |
|   - Targeted CWE-1236 Sanitization (Pure numbers excluded from quote escaping)    |
|   - Fixed-Point Decimal Serialization (0.00 cash/pnl, int BIST, 6 decimals TEFAS) |
+-----------------------------------------------------------------------------------+
```

---

## 3. Interface & Data Model Definitions

### 3.1. Corporate Action Event Model (`src/core/models.py`)

```python
@dataclass
class CorporateAction:
    asset_code: str
    effective_date: date
    action_type: str  # "SPLIT", "REVERSE_SPLIT", "DIVIDEND"
    split_factor: Decimal  # e.g. Decimal("10000.0") for 10,000:1
```

### 3.2. Targeted CSV Sanitizer (`src/core/utils.py`)

```python
import re
from decimal import Decimal

NUMERIC_PATTERN = re.compile(r"^-?\d+(\.\d+)?([eE][-+]?\d+)?$")

def sanitize_csv_cell(val: object) -> object:
    """
    Escapes leading formula trigger characters (=, +, @, tab, CR, or - followed by non-numeric syntax)
    to prevent CSV formula injection (CWE-1236) while strictly preserving negative numeric data.
    """
    if val is None:
        return ""
    
    if isinstance(val, (int, float, Decimal)):
        return val

    val_str = str(val).strip()
    if not val_str:
        return ""

    # If it is a clean signed or unsigned number, do NOT escape
    if NUMERIC_PATTERN.match(val_str):
        return val_str

    # Only escape if starts with dangerous triggers
    if val_str.startswith(("=", "+", "@", "\t", "\r")):
        return f"'{val_str}"
    
    if val_str.startswith("-"):
        # If starts with '-' but is not purely numeric (e.g. -SUM(A1:A10)), escape
        rest = val_str[1:].strip()
        if not NUMERIC_PATTERN.match(rest):
            return f"'{val_str}"

    return val_str
```

### 3.3. Trade Execution Discretization & Deadband (`src/backtest/simulator.py`)

```python
def calculate_order_quantity(
    target_capital: Decimal,
    price: Decimal,
    asset_type: AssetType,
    min_trade_threshold: Decimal = Decimal("100.0"),
    portfolio_nav: Decimal = Decimal("0.0")
) -> Decimal:
    """
    Calculates executable order quantity with exchange lot rules and minimum trade deadbands.
    """
    if price <= Decimal("0"):
        return Decimal("0")

    effective_min_val = max(min_trade_threshold, portfolio_nav * Decimal("0.001"))
    raw_trade_value = target_capital

    if abs(raw_trade_value) < effective_min_val:
        return Decimal("0")  # Suppress rebalance noise

    if asset_type == AssetType.EQUITY:
        # BIST whole-share lotting
        qty = Decimal(int(target_capital / price))
    elif asset_type in (AssetType.TEFAS_FUND, AssetType.BES_FUND):
        qty = (target_capital / price).quantize(Decimal("0.000001"))
    else:
        qty = (target_capital / price).quantize(Decimal("0.0001"))

    return qty
```

---

## 4. Module-by-Module Implementation Plan

### 4.1. `src/market/adapters/gold_adapter.py`
- Modify `get_gold_history(start_date, end_date)`:
  - Extract dates from `gold_map = _fetch_series("GC=F")` and `usd_map = _fetch_series("USDTRY=X")`.
  - Form the **union of dates** $\mathcal{D} = \mathcal{D}_{gold} \cup \mathcal{D}_{usd}$.
  - Forward-fill missing ounce values on US holiday dates using the previous trading day's ounce close.
  - Calculate `gram_gold_tl = (ons_usd_filled / 31.1035) * usd_try_current`.

### 4.2. `src/backtest/data_loader.py` & `src/market/historical_cache.py`
- **Cache Purge & Ingestion Guard**:
  - Add `clean_corrupt_cache_records()` to purge any historical `GLD` records $< 500\text{ TL}$ between 2022 and 2026.
  - In `_save_prices_to_cache` and `HistoricalDataLoader.load_data`, validate incoming prices against bad-tick collars:
    - BIST stocks: Reject $>25\%$ daily jump.
    - Commodity/FX/Funds: Reject $>80\%$ single-day drop without split registry confirmation.
- **Corporate Action Support**:
  - Add built-in `KNOWN_FUND_SPLITS = {"TI3": [(date(2025, 1, 20), Decimal("10000.0"))]}`.
  - Expose `get_adjusted_price(code, date)` for `SignalEngine` and `get_nominal_price(code, date)` for `MockOEMS`.

### 4.3. `src/backtest/simulator.py` (MockOEMS) & `src/portfolio/allocator.py`
- **Corporate Action Execution**:
  - In simulation step on date $T$, check if any held asset has a split on date $T$.
  - If so, update `holding.quantity *= split_factor` and `holding.cost_basis /= split_factor`.
- **Lot Discretization & Dust Sweep**:
  - Enforce `math.floor` integer quantities for `AssetType.EQUITY`.
  - Implement position closing dust sweep: if remaining holding value $< \max(100\text{ TL}, 0.1\%\text{ NAV})$, close the entire position.

### 4.4. `src/dashboard/routes/backtest.py`
- Refactor `export_trades_csv()`:
  - Format monetary fields to 2 decimal places: `f"{Decimal(t['pnl']):,.2f}"`.
  - Format quantities to appropriate precision based on asset type.
  - Replace `0E-18` with `"0.00"`.
  - Ensure negative numbers serialize cleanly as `-1002.42` without prepended `'`.

---

## 5. Test Seams & Acceptance Criteria

| ID | Test Target | Test Type | Acceptance Criteria |
|:---|:------------|:----------|:--------------------|
| **T1** | Gold US Holiday Alignment | Unit (`test_gold_adapter.py`) | On 2023-01-02 and 2025-06-19, `GLD` price $> 1000\text{ TL}$, matching previous COMEX settle $\times$ TCMB rate. Zero sub-lira prices. |
| **T2** | Bad Tick Rejection | Unit (`test_data_loader.py`) | Inserting a corrupt $0.11\text{ TL}$ tick is intercepted, rejected, and forward-filled from last valid price. |
| **T3** | TEFAS Split Dual-Layer | Unit (`test_fund_split.py`) | `TI3` on 2025-01-20: RSI indicator shows continuous line without crash; held quantity scales $\times 10,000$, P&L stays continuous (zero false loss). |
| **T4** | Discrete BIST Lots | Unit (`test_lot_sizing.py`) | Orders for `THYAO`, `KCHOL`, `TUPRS` are strictly integer quantities (e.g. 69.0, not 69.38). |
| **T5** | Dust Sweep & Deadband | Unit (`test_dust_sweep.py`) | Trades with $|\Delta V| < 100\text{ TL}$ are skipped; liquidating positions closes $100\%$ without leftover $0.00008$ shares. |
| **T6** | CSV Export Formatting | Unit (`test_csv_export.py`) | Output CSV contains no leading single quotes on negative numbers (`-1002.42`), no `0E-18` strings, and clean fixed-point decimals. |
| **T7** | Full Backtest Regression | Integration (`test_backtest_full.py`) | 2023–2026 backtest runs without multi-billion TL portfolio inflation; returns and Sharpe ratio match realistic market boundaries. |

---

## 6. Migration & Database Cache Plan

1. **SQLite Disk Cache Cleanup**:
   - Automatically execute on startup/loader initialization:
     ```sql
     DELETE FROM historical_prices WHERE asset_code = 'GLD' AND CAST(price AS REAL) < 500.0;
     ```
2. **Backward Compatibility**:
   - Existing database schemas (`medici.db`) require no schema migration as changes operate entirely within the backtest simulation, data loader, and reporting layers.

---

## 7. Dependency & Performance Analysis

- **Performance**: Component-level forward fill operates entirely in memory using Python dictionaries with $\mathcal{O}(N)$ complexity for $N \approx 1000$ dates ($< 5\text{ ms}$).
- **External Dependencies**: Zero new external dependencies. Utilizes existing `numpy`, `httpx`, and standard library `csv`, `re`, `decimal`.

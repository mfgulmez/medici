# ADR 0006: Backtest Data Hygiene, Corporate Actions, and Execution Integrity

**Status**: Accepted
**Date**: 2026-08-20
**Context**: Resolution of backtest simulation anomalies, 10,000x portfolio value inflation, fund split distortions, and CSV formatting corruption.

## Context

Analysis of historical backtest trade logs revealed critical discrepancies:
1. **Multi-Market Desynchronization**: Foreign market holiday closures (e.g. COMEX US holidays) caused composite assets like Gram Gold (`GLD`) to ingest corrupt sub-lira prices (~0.11 TL), generating artificial +970,000% gains and inflating portfolio values from ~1M TL to >1.2B TL.
2. **Unadjusted Fund Share Splits**: TEFAS funds (e.g., `TI3` 10,000:1 split on 2025-01-20) caused false -99.99% single-day losses followed by multi-billion share purchases.
3. **Execution Modeling Gaps**: BIST spot equities executed in fractional lot quantities (e.g., 0.21 shares) with micro-dust orders (<0.01 TL), violating physical exchange constraints.
4. **CSV Data Corruption**: `sanitize_csv_cell()` prepended `'` to numeric negative values to prevent CWE-1236, while unquantized `Decimal` objects emitted scientific notation (`0E-18`) and 28-digit precision.

## Decisions

### D1: Multi-Market Component-Level Forward Fill & Bad Tick Ingestion Guard

**Decision**: 
1. **Component-Level Forward Fill**: In `GoldAdapter.get_gold_history()`, independent time-series (`GC=F` and `USDTRY=X`) are individually forward-filled across the union of dates prior to cross-multiplication. When COMEX is closed, the last known ounce settlement price is paired with the live TCMB/Yahoo USD/TRY rate.
2. **Bad Tick Filter**: `HistoricalDataLoader` and `HistoricalPriceRepository` enforce zero look-ahead sanity bounds:
   - For BIST equities: Reject daily price jumps exceeding $\pm 25\%$ (outside official BIST circuit breaker bands) unless confirmed by corporate action metadata.
   - For Commodities / FX / Funds: Reject single-day price drops $> 80\%$ or jumps $> 100\%$ without split metadata. Corrupt records are discarded and forward-filled from the last valid price.

### D2: Dual-Layer Corporate Action & Fund Share Split Architecture

**Decision**:
1. **Split Detection & Registry**: `HistoricalDataLoader` maintains a verified Corporate Action Registry for fund/stock splits (e.g. `TI3`: 2025-01-20, factor 10,000:1) with automated step-drop detection ($>75\%$ discrete drop matching clean powers of 10).
2. **Dual-Layer Architecture**:
   - **Signal Engine**: Receives backwards split-adjusted time series ($P_{adj} = P / \text{SplitFactor}$) to prevent false indicator cliffs (RSI, Bollinger Bands, Moving Averages).
   - **Portfolio Ledger / OEMS**: Maintains raw nominal execution prices. On effective split date $T_{split}$, the engine triggers an internal zero-cash corporate action:
     $$Quantity_{new} = Quantity_{old} \times Factor, \quad CostBasis_{new} = CostBasis_{old} / Factor$$
   - **CSV Export & Reports**: Reflect actual nominal execution prices with mathematically continuous P&L and cost basis.

### D3: Asset-Class Aware Lot Discretization & Dynamic Dust Sweep

**Decision**:
1. **Asset-Class Aware Lot Sizing**:
   - `AssetType.EQUITY` (BIST stocks): Strict integer lot discretization ($\text{quantity} = \lfloor \text{capital} / \text{price} \rfloor$, $\text{lot size} = 1$). No fractional share trading on BIST. Residual cash remains in cash balance.
   - `AssetType.TEFAS_FUND`: High-precision fund units quantized to 6 decimal places (TEFAS standard).
   - `AssetType.GOLD` / `AssetType.CURRENCY`: Quantized to 4 decimal places.
2. **Rebalance Deadband (Min Trade Threshold)**:
   - For rebalancing orders, if trade value $|\Delta V| < \max(100.0\text{ TL}, 0.001 \times \text{Portfolio NAV})$, the trade is suppressed to avoid turnover churn and commission drag.
3. **Full Dust Sweep Policy**:
   - When reducing a position, if the residual holding value would fall below the threshold ($< 100\text{ TL}$ or $< 1\text{ lot}$ for equities), the order is automatically rounded up to close $100\%$ of the holding, eliminating micro-dust residue.

### D4: Type-Safe CSV Export & Fixed-Point Decimal Formatting

**Decision**:
1. **Targeted CWE-1236 Sanitization**:
   - `sanitize_csv_cell()` updated to check whether the input is a pure numeric string (regex `^-?\d+(\.\d+)?$`) or numeric instance (`int`, `float`, `Decimal`). Pure numbers are NEVER prepended with `'`.
   - Only strings starting with `=`, `+`, `@`, `\t`, `\r` or `-` followed by non-numeric/alpha syntax are escaped.
2. **Fixed-Point Decimal Serialization**:
   - Monetary values (`commission`, `stopaj`, `net_proceeds`, `pnl`) formatted to 2 decimal places (`0.00`).
   - Units formatted to var-type precision: integers for BIST equities, 6 decimals for TEFAS, 4 decimals for Gold/FX.
   - Zero values explicitly formatted as `"0.00"` (eliminating `0E-18`, `0E-27` scientific notation).
   - `BUY` trade P&L consistently output as `"0.00"`.

## Consequences

- **Positive**:
  - Eliminates artificial multi-billion lira profit distortions caused by holiday data mismatches.
  - Fixes -99.99% single-day fund split losses while protecting indicator continuity.
  - Ensures 100% compliance with BIST exchange lot rules and eliminates micro-dust transactions.
  - Generates institutional-grade, clean, Excel/Sheets-compatible CSV files without quote corruption or scientific notation.
- **Negative**:
  - Slightly increases complexity in `HistoricalDataLoader` for split factor tracking.
  - BIST integer lot rounding may leave small residual cash buffers (typically $< 100\text{ TL}$).

## Verification Plan

1. **Unit Tests**:
   - `test_gold_adapter_us_holiday_forward_fill`: Verify Gold price on Juneteenth/Thanksgiving matches previous settlement $\times$ TCMB rate.
   - `test_tefas_split_dual_layer`: Verify `TI3` 10,000:1 split executes with continuous P&L and smooth RSI.
   - `test_lot_discretization_and_dust_sweep`: Verify BIST equities trade only in integer lots and micro-orders are eliminated.
   - `test_csv_export_formatting_and_sanitization`: Verify negative numbers format cleanly (`-1002.42`) without quotes, and formula injection strings (`=cmd`) remain escaped.
2. **Full Backtest Regression**: Run 2023–2026 backtest to confirm final portfolio value and trade records are mathematically realistic.


# Engineering Specification: Backtest Frontend Attribution, Tax Drag & Trade Auditability

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related PRD**: [PRD: Backtest Frontend Attribution, Tax Drag & Trade Auditability](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/backtest-frontend-attribution-and-auditability-prd.md)  
**Related ADRs**: [ADR 0008](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0008-corporate-action-execution-and-settlement-integrity.md), [ADR 0009](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0009-tefas-forward-pricing-and-stop-loss-gap-slippage.md), [ADR 0010](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0010-cash-overlay-attribution-and-dynamic-sweep-indexing.md)  
**Date**: 2026-08-20  

---

## 1. Technical Problem Statement

Medici's backtest engine outputs dual-track performance metrics, settlement bounds, tax drag, and stop-loss logs, but the **FastAPI response serializer (`src/services/backtest.py`)** and the **React Dashboard Client (`src/dashboard-client`)** do not consume or render these fields:

1. **API Pipeline Serialization Gap:** `BacktestService.run_backtest()` constructs a `raw_response` dict omitting `pure_trading_return_pct`, `cash_yield_return_pct`, `pure_trading_sharpe`, `total_stopaj_paid`, `total_commissions_paid`, and `tax_drag_pct`.
2. **Standard Results KPI Deficit (`StandardResults.jsx`):** Only aggregate nominal and real returns are rendered. Users cannot distinguish pure signal alpha from uninvested cash repo yield.
3. **Trade Log Opacity (`TradeLogTable.jsx`):**
   - The table only displays `trade_date`, omitting `settlement_date` ($T+\text{Valör}$).
   - Withholding tax (`stopaj`) deductions are omitted.
   - All sell orders render identically, with no visual tag indicating whether an exit was triggered by a **Trailing Stop (%3.5)**, **ATR Hard Stop**, or **Target Rebalance**.
   - Fractional fund quantities (e.g. `1,981.670000`) and integer equity lots are formatted with a rigid `.toFixed(2)`.
4. **Form Configuration Inconsistency (`BacktestForm.jsx`):** `accrue_cash_yield` defaults to `true`, conflicting with GIPS 2020 pure alpha evaluation standards.

---

## 2. Proposed Architecture Changes

```
+----------------------------------------------------------------------------------------------------+
|                                    src/services/backtest.py                                        |
|                                       BacktestService                                              |
|   - Include attribution & tax metrics in raw_response payload:                                     |
|       * pure_trading_return_pct, cash_yield_return_pct, pure_trading_sharpe                        |
|       * total_stopaj_paid, total_commissions_paid, tax_drag_pct                                    |
|       * trade_log[*].settlement_date, trade_log[*].stopaj, trade_log[*].reason                     |
+--------------------------------------------------+-------------------------------------------------+
                                                   |  JSON Payload via POST /api/backtest/run
                                                   v
+----------------------------------------------------------------------------------------------------+
|                               src/dashboard-client/src/components/                                 |
+--------------------------------------------------+-------------------------------------------------+
|                                                  |
|   +----------------------------------------------v---------------------------------------------+   |
|   | backtest/BacktestForm.jsx                                                                  |   |
|   |   - Default accrue_cash_yield = false (Pure Alpha by Default)                              |   |
|   |   - Add tooltip: "Simulates uninvested cash earning overnight repo / PPF yield"            |   |
|   +----------------------------------------------+---------------------------------------------+   |
|                                                  |
|   +----------------------------------------------v---------------------------------------------+   |
|   | backtest/results/StandardResults.jsx                                                       |   |
|   |   - Add Secondary Attribution KPI Grid:                                                    |   |
|   |       [ Strateji Alfası ] [ Nakit Neması (PPF) ] [ Stopaj / Vergi Yükü ] [ Net Komisyon ]  |   |
|   +----------------------------------------------+---------------------------------------------+   |
|                                                  |
|   +----------------------------------------------v---------------------------------------------+   |
|   | ui/TradeLogTable.jsx                                                                       |   |
|   |   - Add 'Valör Tarihi' column (shows T+Valör date or 'T+0' badge)                          |   |
|   |   - Add 'Stopaj (₺)' column                                                                |   |
|   |   - Add 'İşlem Tipi' badge (Alım, Satım, İzsüren Stop, ATR Stop)                           |   |
|   |   - Precision lot formatting (integers for stocks, 4-6 decimals for funds)                 |   |
|   +--------------------------------------------------------------------------------------------+   |
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Interface & Schema Definitions

### 3.1. Backend API Response Payload (`src/services/backtest.py`)

```python
# Updated raw_response payload in BacktestService.run_backtest
raw_response = {
    "status": "success",
    "message": "Backtest completed.",
    "result_id": saved_result_id,
    "return_pct": result.total_return_pct,
    "pure_trading_return_pct": result.pure_trading_return_pct,
    "cash_yield_return_pct": result.cash_yield_return_pct,
    "pure_trading_sharpe": result.pure_trading_sharpe,
    "max_dd_pct": result.max_drawdown_pct,
    "sharpe_ratio": result.sharpe_ratio,
    "sortino_ratio": result.sortino_ratio if result.sortino_ratio is not None else 0.0,
    "calmar_ratio": result.calmar_ratio if result.calmar_ratio is not None else 0.0,
    "total_stopaj_paid": float(result.total_stopaj_paid),
    "total_commissions_paid": float(result.total_commissions_paid),
    "tax_drag_pct": result.tax_drag_pct,
    "total_trades": result.total_trades_executed,
    "daily_snapshots": snapshots,
    "trade_log": formatted_trades,
    # ... extended analytics ...
}
```

And in `formatted_trades`:
```python
formatted_trades.append(
    {
        "trade_date": str(t.trade_date),
        "settlement_date": str(t.settlement_date) if t.settlement_date else None,
        "asset_code": t.asset_code,
        "action": t.action,
        "reason": getattr(t, "reason", None),
        "quantity": float(t.quantity),
        "execution_price": float(t.execution_price),
        "commission": float(t.commission),
        "stopaj": float(t.stopaj),
        "net_proceeds": float(t.net_proceeds),
        "pnl": float(t.pnl) if t.pnl is not None else None,
        "pnl_pct": float(t.pnl_pct)
        if hasattr(t, "pnl_pct") and t.pnl_pct is not None
        else None,
    }
)
```

---

### 3.2. Frontend Component Specifications

#### 1. `StandardResults.jsx` Attribution Cards
Add an attribution KPI row below the primary return cards:

```jsx
<div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
  <Card title="Strateji Alfası (Pure Alpha)">
    <CardValue className={(activeResult.pure_trading_return_pct ?? 0) >= 0 ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]'}>
      {(activeResult.pure_trading_return_pct ?? 0) >= 0 ? '+' : ''}{(activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0).toFixed(2)}%
    </CardValue>
  </Card>
  <Card title="Nakit Neması (PPF Overlay)">
    <CardValue className="text-blue-400">
      +{(activeResult.cash_yield_return_pct ?? 0).toFixed(2)}%
    </CardValue>
  </Card>
  <Card title="Vergi Yükü (Stopaj Drag)">
    <CardValue subtitle={`Ödenen Stopaj: ${formatMoney(activeResult.total_stopaj_paid ?? 0)}`} className="text-amber-400">
      {(activeResult.tax_drag_pct ?? 0).toFixed(2)}%
    </CardValue>
  </Card>
  <Card title="Toplam Komisyon">
    <CardValue className="text-gray-300">
      {formatMoney(activeResult.total_commissions_paid ?? 0)}
    </CardValue>
  </Card>
</div>
```

#### 2. `TradeLogTable.jsx` Columns & Precision Formatting
Enhance the table header and rows:

| Column Header | Field | Rendering Logic |
| :--- | :--- | :--- |
| **İşlem Tarihi** | `trade_date` | YYYY-MM-DD |
| **Valör Tarihi** | `settlement_date` | If `settlement_date == trade_date` $\rightarrow$ `<span class="badge">T+0</span>`, else formatted date |
| **Varlık** | `asset_code` | Bold uppercase ticker |
| **İşlem** | `action` + `reason` | Color-coded `ALIM` / `SATIM`, with badge for `[İzsüren Stop]` |
| **Adet** | `quantity` | If integer $\rightarrow$ `142`, if float $\rightarrow$ `1,981.6700` |
| **Fiyat** | `execution_price` | `₺123.45` |
| **Stopaj** | `stopaj` | `₺12.50` (or `-` if 0.0) |
| **Net P&L** | `pnl` + `pnl_pct` | `+₺450.00 (+4.50%)` (green) / `-₺210.00` (red) |

---

## 4. Test Seams & Acceptance Criteria

### 4.1. Automated Unit Tests (`tests/unit/api/test_api_backtest_attribution.py`)
- **TC-01:** Test `POST /api/backtest/run` returns 200 OK and validates presence of `pure_trading_return_pct`, `cash_yield_return_pct`, `total_stopaj_paid`, `tax_drag_pct`.
- **TC-02:** Verify `trade_log` items contain `settlement_date` and `stopaj` fields.
- **TC-03:** Verify `accrue_cash_yield=False` yields `cash_yield_return_pct == 0.0` and `pure_trading_return_pct == return_pct`.

### 4.2. Frontend Component & Build Verification
- **TC-04:** Execute `npm run build` inside `src/dashboard-client/` to verify zero JSX / syntax errors.
- **TC-05:** Verify graceful fallback if `activeResult` lacks attribution properties (backward compatibility).

---

## 5. Migration & Backward Compatibility Plan

Existing backtest records saved in `data/backtest_results/*.json` prior to v1.2.0 may omit `pure_trading_return_pct` or `tax_drag_pct`.
- All frontend component accessors use safe nullish coalescing (`activeResult.pure_trading_return_pct ?? activeResult.return_pct ?? 0`).
- No database migration or file mutation is required for legacy results.

---

## 6. Dependency Analysis & Medici Standards

- **Python Requirements:** Python 3.12, FastAPI, Pydantic v2.
- **Frontend Requirements:** React 18, Vite, `@hookform/resolvers/zod`, `framer-motion`, TailwindCSS.
- **Quality Gates:** 100% test pass rate, linting clean, build artifact generation verified.

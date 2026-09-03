# Engineering Specification: API-Driven TCMB Policy Rate & Dynamic Risk-Free Rate Integration

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related Specs**: [optimizer-to-backtest-parameter-provenance-and-parity-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/optimizer-to-backtest-parameter-provenance-and-parity-spec.md)  
**Date**: 2026-08-24  

---

## 1. Technical Problem Statement

In Medici's quantitative backtesting and strategy optimization pipelines, the **risksiz getiri oranı (*risk_free_rate*)** and **nakit nemalandırma oranı (*cash_yield_rate*)** suffer from static hardcoding and disconnect from live TCMB monetary policy data:

1. **Frontend Disconnect in `BacktestForm.jsx`:**
   * `BacktestForm.jsx` lacks a `risk_free_rate` input field in its Zod schema and UI.
   * `cash_yield_rate` is hardcoded to a static default of `0.40` (40%).
   * Although the frontend already has access to live TCMB policy rate via `useMarketOverview()` (`GET /api/market/all`), this live rate is not auto-populated into backtest and optimization requests.

2. **Backend Static Fallback in `src/backtest/models.py` & `src/services/backtest.py`:**
   * `BacktestRequest` and `OptimizeRequest` default `risk_free_rate` to `get_default_risk_free_rate()`, which reads a static `0.425` (42.5%) environment baseline.
   * When `risk_free_rate` is omitted or set to `None`, `BacktestService` does not query `market_service.get_policy_rate()`.
   * **Impact on Performance Metrics:** Sharpe and Sortino ratios measure excess return over the risk-free rate:
     \[
     \text{Excess Return}_t = R_t - \frac{r_f}{252}
     \]
     When the live policy rate is 50.0% but the engine uses a static 42.5%, Sortino and Sharpe scores miscalculate downside risk and hurdle performance.

---

## 2. Proposed Architecture Changes

```
+----------------------------------------------------------------------------------------------------+
|                         src/dashboard-client/src/components/backtest/                              |
|                                       BacktestForm.jsx                                             |
|   - Auto-Hydration from API:                                                                       |
|       * useMarketOverview() fetches /api/market/all -> extracts policy_rate (e.g. 50.0)            |
|       * Form defaults risk_free_rate and cash_yield_rate to live policy_rate                        |
|   - UI Exposure:                                                                                   |
|       * Render "Risksiz Getiri Oranı / TCMB Faizi (% Yıllık)" input (% format)                     |
|       * Display live badge: "⚡ Canlı TCMB Faizi: %{policy_rate}"                                  |
|   - Zod Preprocessing: Accept either % format (50.0) or decimal (0.50), normalize to 0.50          |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   | HTTP POST /api/backtest/run or /api/optimize/run
                                                   v
+----------------------------------------------------------------------------------------------------+
|                                    src/backtest/models.py                                          |
|                              BacktestRequest & OptimizeRequest                                     |
|   - risk_free_rate: float | None = None (Allows explicit None to trigger dynamic service fallback) |
|   - normalize_risk_free_rate validator converts % inputs (e.g. 50.0 -> 0.50)                       |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   v
+----------------------------------------------------------------------------------------------------+
|                                    src/services/backtest.py                                        |
|                                         BacktestService                                            |
|   - 3-Tier Resolution Hierarchy for risk_free_rate:                                                |
|       1. Explicit Request Override (req.risk_free_rate if provided)                                |
|       2. Dynamic Live TCMB Rate (market_service.get_policy_rate() -> float(rate) / 100.0)         |
|       3. Static Fallback Baseline (get_default_risk_free_rate() -> 0.425)                          |
|   - Pass resolved risk_free_rate into BacktestConfig and StrategyOptimizer                         |
|   - Persist non-null resolved risk_free_rate in saved result JSON                                  |
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Interface Definitions & Signatures

### 3.1. `BacktestRequest` and `OptimizeRequest` ([`src/backtest/models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py))

```python
class BacktestRequest(BaseModel):
    # ...
    accrue_cash_yield: bool = True
    cash_yield_rate: float | None = None
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)
    use_dynamic_inflation: bool = True
    risk_free_rate: float | None = (
        None  # None indicates dynamic resolution from market_service
    )


class OptimizeRequest(BaseModel):
    # ...
    accrue_cash_yield: bool = True
    cash_yield_rate: float | None = None
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)
    use_dynamic_inflation: bool = True
    risk_free_rate: float | None = (
        None  # None indicates dynamic resolution from market_service
    )
```

### 3.2. `BacktestService` Dynamic Resolution ([`src/services/backtest.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/services/backtest.py))

```python
def _resolve_risk_free_rate(self, requested_rate: float | None) -> float:
    """Resolve risk_free_rate using 3-tier hierarchy: request > live TCMB API > fallback."""
    if requested_rate is not None:
        return (
            float(requested_rate) / 100.0
            if requested_rate > 1.0
            else float(requested_rate)
        )

    try:
        if self.market_service and hasattr(self.market_service, "get_policy_rate"):
            live_rate = self.market_service.get_policy_rate()
            if live_rate is not None:
                val = float(live_rate)
                return val / 100.0 if val > 1.0 else val
    except Exception as e:
        logger.warning(f"Failed to fetch live policy rate for backtest: {e}")

    return get_default_risk_free_rate()
```

### 3.3. `BacktestForm.jsx` UI Specification ([`BacktestForm.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.jsx))

```javascript
// Zod Schema definition
risk_free_rate: z.preprocess(
  (val) => (val === '' || val === null || val === undefined || isNaN(Number(val)) ? undefined : Number(val)),
  z.number().min(0).max(100).optional().nullable()
),

// Auto-population effect
const { data: marketData } = useMarketOverview();

React.useEffect(() => {
  if (marketData?.policy_rate && !getValues('risk_free_rate')) {
    const rateNum = Number(marketData.policy_rate);
    const displayRate = rateNum <= 1.0 ? rateNum * 100 : rateNum;
    setValue('risk_free_rate', displayRate);
    if (!getValues('cash_yield_rate')) {
      setValue('cash_yield_rate', displayRate);
    }
  }
}, [marketData, setValue, getValues]);

// UI Input Block with Live Badge
<div className="space-y-1">
  <div className="flex items-center justify-between">
    <label htmlFor="risk_free_rate_input" className="block text-xs text-[var(--color-text-secondary)]">
      Risksiz Getiri Oranı (TCMB Faizi % Yıllık)
    </label>
    {marketData?.policy_rate && (
      <span className="text-[10px] text-[var(--color-primary)] font-mono">
        ⚡ Canlı TCMB: %{Number(marketData.policy_rate).toFixed(1)}
      </span>
    )}
  </div>
  <input
    id="risk_free_rate_input"
    type="number"
    step="0.5"
    placeholder={marketData?.policy_rate ? String(marketData.policy_rate) : "50.0"}
    {...register("risk_free_rate", { valueAsNumber: true })}
    className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1.5 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
  />
</div>
```

---

## 4. Test Seams and Acceptance Criteria

| Test ID | Category | Target File | Description & Assertion |
| :--- | :--- | :--- | :--- |
| **AC-R1** | Unit | `tests/unit/test_backtest_service_rates.py` | Verify `BacktestService.run_backtest` resolves `market_service.get_policy_rate()` (50.0% -> `0.50`) when `req.risk_free_rate` is `None`. |
| **AC-R2** | Unit | `tests/unit/test_backtest_service_rates.py` | Verify `BacktestService.run_backtest` honors explicit override when user supplies `req.risk_free_rate = 0.35` (35%). |
| **AC-R3** | Unit | `tests/unit/test_backtest_service_rates.py` | Verify graceful fallback to `get_default_risk_free_rate()` (0.425) when `market_service.get_policy_rate()` throws an exception. |
| **AC-R4** | Integration | `tests/integration/test_market_to_backtest_rate_flow.py` | Verify optimizer and standard backtest both receive and log the live TCMB rate end-to-end. |
| **AC-R5** | Frontend | `BacktestForm.jsx` | Verify `useMarketOverview` hydrates `risk_free_rate` and form submit normalizes `%50` to `0.50` in request body. |

---

## 5. Migration & Backwards Compatibility

* **Existing Results:** Historical result files in `data/backtest_results/` and `data/optimizer_results/` retain their existing `risk_free_rate` entries without modification.
* **API Compatibility:** The API continues to accept decimal floats (`0.50`), integers (`50`), strings (`"50"`), or `None` (triggering live resolution), ensuring 100% backwards compatibility with external scripts.

---

## 6. Dependency Analysis

* **Dependencies:** No new third-party libraries required.
* **Affected Modules:**
  * `src/backtest/models.py`
  * `src/services/backtest.py`
  * `src/dashboard-client/src/components/backtest/BacktestForm.jsx`
  * `src/dashboard-client/src/components/backtest/results/StandardResults.jsx`

# Engineering Specification: Optimizer-to-Backtest Parameter Provenance, UI Sync & Execution Parity

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0003](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0003-optimizer-persistence-and-parameter-provenance.md), [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md)  
**Date**: 2026-08-24  

---

## 1. Technical Problem Statement

In Medici's quantitative strategy optimization and backtesting pipeline, applying top candidate parameters from an optimization study (`POST /api/optimize/run`) to a standard backtest (`POST /api/backtest/run`) suffers from **critical parameter dropping, silent fallback drift, and UI/Engine desynchronization**:

1. **Frontend Input Omission in `BacktestForm.jsx`:**
   * When a user selects **"Uygula & Test Et"** on an optimizer candidate (e.g. Candidate #2 with `sma_short: 31, sma_long: 173, trailing_stop_atr_multiplier: 1.898x`), [`Backtest.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/pages/Backtest.jsx#L130-L137) passes these parameters to `BacktestForm.jsx` via `externalParams`.
   * [`BacktestForm.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.jsx#L143-L177) hydrates these values into `react-hook-form` state.
   * However, in the standard backtest configuration JSX accordion, **no `<input>` elements exist** for `sma_short`, `sma_long`, and `trailing_stop_atr_multiplier`.
   * As a result, upon form submission or user interaction, these unregistered fields are dropped or excluded from the serialized payload sent to the backend.

2. **Silent Engine Fallback & Execution Drift (`src/services/backtest.py`):**
   * In [`BacktestService.run_backtest()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/services/backtest.py#L118-L137), when `req.sma_short`, `req.sma_long`, or `req.trailing_stop_atr_multiplier` are received as `None`, the service silently falls back to hardcoded defaults (`SMA 50`, `SMA 200`, `2.5x ATR`).
   * **Real Impact:** For Candidate #2, running with `SMA 50/200` instead of `SMA 31/173` and `2.5x` trailing stop instead of `1.898x` altered trade entry/exit dates across the 3.6-year period, triggering 12 extra trades (718 vs 706) and turning an expected **+3.09% gain into a -1.81% loss**.

3. **Loss of Provenance & Persistence Corruption (`BacktestConfig`):**
   * [`BacktestService.run_backtest()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/services/backtest.py#L62-L82) constructs `BacktestConfig` without passing `sma_short`, `sma_long`, `trailing_stop_atr_multiplier`, `profit_take_ratio`, or `cooldown_days`.
   * Consequently, the persisted JSON record ([`data/backtest_results/bt_...json`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/data/backtest_results/bt_20260824_002608_3y-BIST30-bayesian-s_sr-6.87.json)) saves all these critical strategy parameters as `null`, destroying auditability and reproducibility.

4. **Inversion Vulnerability (`sma_short >= sma_long`):**
   * Neither the frontend form schema nor the backend Pydantic model currently validates that `sma_short < sma_long`. Inverted values crash trend gating logic and cause deadlock.

---

## 2. Proposed Architecture Changes

```
+----------------------------------------------------------------------------------------------------+
|                         src/dashboard-client/src/components/backtest/                              |
|                                       BacktestForm.jsx                                             |
|   - Progressive Disclosure UI:                                                                     |
|       * When enable_trend_filter == true: Render sma_short & sma_long inputs                       |
|       * When enable_trailing_stop == true: Render trailing_stop_atr_multiplier input               |
|   - Zod Schema Cross-Validation:                                                                   |
|       * Enforce sma_short < sma_long                                                               |
|   - Hydration: Integer rounding via Math.round() for SMA periods                                   |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   | HTTP POST /api/backtest/run (BacktestRequest)
                                                   v
+----------------------------------------------------------------------------------------------------+
|                                    src/backtest/models.py                                          |
|                                BacktestRequest & BacktestConfig                                    |
|   - Pydantic Model Validators:                                                                     |
|       * Validate sma_short < sma_long when enable_trend_filter is True (Fail-Fast 422)             |
|       * Coerce SMA periods to integers: int(round(v))                                              |
|       * BacktestConfig stores exact resolved values (non-null)                                     |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   v
+----------------------------------------------------------------------------------------------------+
|                                    src/services/backtest.py                                        |
|                                         BacktestService                                            |
|   - run_backtest(req):                                                                             |
|       * Resolve effective parameters (request override -> config -> default)                      |
|       * Instantiate BacktestConfig with FULL resolved parameters                                   |
|       * Instantiate StrategyRules with identical resolved parameters                               |
|       * Ensure 100% execution and persistence parity with StrategyOptimizer                        |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   v
+----------------------------------------------------------------------------------------------------+
|                         src/dashboard-client/src/components/backtest/                              |
|                                  StandardResults.jsx & History                                     |
|   - Provenance Badge: Display "⚡ Kaynak Optimizasyon: [ID]" when source_optimization_id is set    |
|   - Parameter Badges: Show resolved SMA short/long and Trailing Stop in strategy summary            |
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Interface Definitions & Signatures

### 3.1. `BacktestRequest` & `BacktestConfig` ([`src/backtest/models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py))

```python
class BacktestConfig(BaseModel):
    # ... existing fields ...
    rsi_oversold: int | None = None
    dip_buy_atr_multiplier: float | None = None
    profit_take_atr_multiplier: float | None = None
    enable_trend_filter: bool = True
    sma_short: int | None = 50
    sma_long: int | None = 200
    profit_take_ratio: float | None = 0.50
    enable_trailing_stop: bool = True
    trailing_stop_atr_multiplier: float | None = 2.5
    cooldown_days: int | None = 3
    min_holding_bars: int | None = 2
    source_optimization_id: str | None = None


class BacktestRequest(BaseModel):
    # ... existing fields ...
    enable_trend_filter: bool = True
    sma_short: int | None = None
    sma_long: int | None = None
    profit_take_ratio: float | None = None
    enable_trailing_stop: bool = True
    trailing_stop_atr_multiplier: float | None = None
    cooldown_days: int | None = None
    min_holding_bars: int | None = None
    source_optimization_id: str | None = None

    @model_validator(mode="after")
    def validate_sma_periods(self) -> "BacktestRequest":
        if (
            self.enable_trend_filter
            and self.sma_short is not None
            and self.sma_long is not None
        ):
            if self.sma_short >= self.sma_long:
                raise ValueError(
                    f"sma_short ({self.sma_short}) must be strictly less than sma_long ({self.sma_long})"
                )
        return self

    @field_validator("sma_short", "sma_long", mode="before")
    @classmethod
    def coerce_int_sma(cls, v: Any) -> int | None:
        if v is None or v == "":
            return None
        try:
            return int(round(float(v)))
        except (ValueError, TypeError):
            return None
```

### 3.2. `BacktestService.run_backtest` ([`src/services/backtest.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/services/backtest.py))

```python
# Parameter Resolution Flow:
sma_short = (
    int(round(req.sma_short))
    if req.sma_short is not None
    else (config.signals.sma_short if config else 50)
)
sma_long = (
    int(round(req.sma_long))
    if req.sma_long is not None
    else (config.signals.sma_long if config else 200)
)
trailing_stop_atr = (
    float(req.trailing_stop_atr_multiplier)
    if req.trailing_stop_atr_multiplier is not None
    else (config.signals.trailing_stop_atr_multiplier if config else 2.5)
)
profit_take_ratio = (
    float(req.profit_take_ratio)
    if req.profit_take_ratio is not None
    else (config.signals.profit_take_ratio if config else 0.50)
)
cooldown = (
    int(req.cooldown_days)
    if req.cooldown_days is not None
    else (config.signals.cooldown_days if config else 3)
)

cfg = BacktestConfig(
    start_date=start,
    end_date=end,
    initial_capital=Decimal(str(req.initial_capital)),
    use_kelly=req.use_kelly,
    use_atr=req.use_atr,
    risk_free_rate=req.risk_free_rate,
    benchmark_tickers=list(BENCHMARK_FUNDS.keys()),
    simulate_valor=True,
    simulate_stopaj=True,
    enable_risk_manager=True,
    max_asset_weight=0.15,
    accrue_cash_yield=req.accrue_cash_yield,
    cash_yield_annual_rate=req.cash_yield_rate,
    inflation_annual_rate=req.inflation_annual_rate,
    use_dynamic_inflation=req.use_dynamic_inflation,
    rsi_oversold=rsi_os,
    dip_buy_atr_multiplier=dip_buy,
    profit_take_atr_multiplier=profit_take,
    enable_trend_filter=req.enable_trend_filter,
    sma_short=sma_short,
    sma_long=sma_long,
    profit_take_ratio=profit_take_ratio,
    enable_trailing_stop=req.enable_trailing_stop,
    trailing_stop_atr_multiplier=trailing_stop_atr,
    cooldown_days=cooldown,
    min_holding_bars=req.min_holding_bars or 2,
    source_optimization_id=req.source_optimization_id,
)
```

### 3.3. `BacktestForm.jsx` UI Specification ([`BacktestForm.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.jsx))

```javascript
// Progressive Disclosure in Advanced Strategy Parameters:
<div className="space-y-2 pb-2 border-b border-white/5">
  <label htmlFor="enable_trend_filter_input" className="flex items-center gap-2 text-xs text-[var(--color-text-main)] cursor-pointer">
    <input id="enable_trend_filter_input" type="checkbox" {...register("enable_trend_filter")} className="accent-[var(--color-primary)]" /> 
    <span>Trend Filtresi (Fiyat ≥ SMA Trend Gating)</span>
  </label>
  {watch("enable_trend_filter") && (
    <div className="grid grid-cols-2 gap-2 pl-5 pt-1">
      <div>
        <label htmlFor="sma_short_input" className="block text-[11px] text-[var(--color-text-secondary)] mb-1">Hızlı SMA Periyot</label>
        <input
          id="sma_short_input"
          type="number"
          placeholder="50"
          {...register("sma_short", { valueAsNumber: true })}
          className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
        />
        {errors.sma_short && <span className="text-[var(--color-danger)] text-[10px]">{errors.sma_short.message}</span>}
      </div>
      <div>
        <label htmlFor="sma_long_input" className="block text-[11px] text-[var(--color-text-secondary)] mb-1">Yavaş SMA Periyot</label>
        <input
          id="sma_long_input"
          type="number"
          placeholder="200"
          {...register("sma_long", { valueAsNumber: true })}
          className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
        />
        {errors.sma_long && <span className="text-[var(--color-danger)] text-[10px]">{errors.sma_long.message}</span>}
      </div>
    </div>
  )}
</div>

<div className="space-y-2 pb-2 border-b border-white/5">
  <label htmlFor="enable_trailing_stop_input" className="flex items-center gap-2 text-xs text-[var(--color-text-main)] cursor-pointer">
    <input id="enable_trailing_stop_input" type="checkbox" {...register("enable_trailing_stop")} className="accent-[var(--color-primary)]" /> 
    <span>İzleyen Zarar Kes (Trailing Stop Loss)</span>
  </label>
  {watch("enable_trailing_stop") && (
    <div className="pl-5 pt-1">
      <label htmlFor="trailing_stop_atr_input" className="block text-[11px] text-[var(--color-text-secondary)] mb-1">İzleyen Stop ATR Çarpanı</label>
      <input
        id="trailing_stop_atr_input"
        type="number"
        step="0.1"
        placeholder="2.5"
        {...register("trailing_stop_atr_multiplier", { valueAsNumber: true })}
        className="w-full bg-black/30 border border-white/10 rounded px-2.5 py-1 text-xs text-[var(--color-text-main)] focus:outline-none focus:border-[var(--color-primary)]"
      />
    </div>
  )}
</div>
```

---

## 4. Test Seams and Acceptance Criteria

| Ticket ID | Test Category | Target File | Description & Assertion |
| :--- | :--- | :--- | :--- |
| **AC-1** | Unit (Schema) | `tests/unit/test_backtest_models.py` | Verify `BacktestRequest` rejects `sma_short >= sma_long` with `ValidationError` and coerces float SMA values to `int`. |
| **AC-2** | Unit (Service) | `tests/unit/test_backtest_service_provenance.py` | Verify `BacktestService.run_backtest` produces `BacktestResult` where `config.sma_short`, `config.sma_long`, `config.trailing_stop_atr_multiplier` match input parameters and are non-null. |
| **AC-3** | Integration (Parity) | `tests/integration/test_optimizer_to_backtest_parity.py` | Run Candidate #2 configuration (`RSI: 24, Dip: 2.454, Profit: 2.766, SMA: 31/173, Ratio: 0.613, Cooldown: 8, Trailing: 1.898`) through `BacktestService` and assert **exact parity: 706 total trades, +3.09% return**. |
| **AC-4** | Frontend (Form) | `src/dashboard-client/src/components/backtest/__tests__/BacktestForm.test.jsx` | Verify progressive disclosure renders `sma_short`, `sma_long`, and `trailing_stop_atr_multiplier` and form submit payload preserves hydrated values. |

---

## 5. Migration & Backwards Compatibility

* **Existing Results:** Historical JSON results in `data/backtest_results/` with `sma_short: null` remain readable. Schema fallbacks safely handle `null` values by defaulting to system baseline without crashing visualizers.
* **Database / Store Migration:** No SQL schema migrations required (`BacktestResultStore` and `OptimizerResultStore` use JSON file serialization).

---

## 6. Dependency Analysis

* **Dependencies:** No new external libraries required.
* **Affected Modules:**
  * `src/backtest/models.py`
  * `src/services/backtest.py`
  * `src/dashboard-client/src/components/backtest/BacktestForm.jsx`
  * `src/dashboard-client/src/components/backtest/results/StandardResults.jsx`

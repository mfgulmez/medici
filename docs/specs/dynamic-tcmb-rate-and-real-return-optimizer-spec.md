# Engineering Specification: Dynamic TCMB Policy Rate Fetching, Time-Varying Risk-Free Rate, and Real Return Optimizer Engine

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related Specs**: 
- [api-driven-risk-free-rate-and-policy-rate-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/api-driven-risk-free-rate-and-policy-rate-spec.md)
- [backtest-hardening-and-dynamic-inflation-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/backtest-hardening-and-dynamic-inflation-spec.md)
- [optimizer-to-backtest-parameter-provenance-and-parity-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/optimizer-to-backtest-parameter-provenance-and-parity-spec.md)  
**Date**: 2026-08-24  

---

## 1. Technical Problem Statement

In Medici's quantitative backtesting, portfolio tracking, and parameter optimization pipelines, macroeconomic interest rate dynamics and hurdle rate attribution exhibit three critical structural flaws:

1. **Static Fallbacks & Hardcoded Policy Rates:**
   * In [`TCMBAdapter.get_policy_rate()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/adapters/tcmb_adapter.py#L106-L108), the method returns a hardcoded `Decimal("37.00")` because TCMB's standard XML endpoint (`today.xml`) only carries currency exchange rates, omitting the 1-week repo auction interest rate.
   * In [`BacktestEngine._update_regime()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/engine.py#L187), the composite regime detector is passed a static `policy_rate = Decimal("50.0")`.

2. **Constant Multi-Year Hurdle Distortion in Sharpe & Sortino Calculations:**
   * Backtests covering multi-year intervals (e.g., 2023-01-01 to 2026-08-24) apply a **single static annualized risk-free rate** (e.g. $r_f = 0.50$ / 50.0%) across all 1,300+ simulation days.
   * **Reality:** In early 2023, TCMB policy rate was 8.5%–15%, whereas in 2024–2026 it reached 50%. Applying 50% across 2023 penalizes 2023 trading returns with an artificially massive hurdle:
     \[
     \text{Daily Excess Return}_t = R_{\text{strategy}, t} - \frac{r_f(t)}{252}
     \]
   * When evaluating pure alpha strategies with low volatility and high cash allocation, a static 50% hurdle forces Sharpe and Sortino ratios to deeply negative levels (e.g., Sharpe -10.92) even when the strategy generated positive execution alpha and minimal drawdown.

3. **Fixed PPF Cash Yield vs. Real Money Market Compounding:**
   * When `accrue_cash_yield` (PPF overlay) is enabled, unallocated cash compounds at a static user rate rather than floating with historical money market yields ($r_f(t) - \text{drag}$).

4. **Missing Inflation-Adjusted Optimization Objectives:**
   * While [`StrategyOptimizer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py) supports `pure_alpha`, `sharpe`, `sortino`, `calmar`, and `return`, it lacks direct optimization objectives for **`real_return` (CPI-deflated real return)** and **`real_cagr`**, preventing algorithms from finding parameter sets that specifically maximize real purchasing power growth over TÜFE inflation.

---

## 2. Proposed Architecture Changes

```
+-------------------------------------------------------------------------------------------------------------+
|                                    TCMB EVDS REST API (Macro Data Provider)                                 |
|   - Inflation: TP.FG.J0 (TÜFE 2003=100 Monthly Index)                                                       |
|   - Policy Rate: TP.KTF17 (1-Hafta Repo İhale Faizi - Policy Rate)                                          |
|   - Fallback Rate: TP.APIFON4 (AOFM - Ağırlıklı Ortalama Fonlama Maliyeti)                                  |
+------------------------------------------------------+------------------------------------------------------+
                                                       |
                                                       v
+-------------------------------------------------------------------------------------------------------------+
|                                 src/market/adapters/evds_adapter.py (EVDSAdapter)                           |
|   - fetch_cpi_history(): Existing TÜFE fetcher                                                              |
|   - [NEW] fetch_policy_rate_history(start_date, end_date): Fetches TP.KTF17 / TP.APIFON4 time series        |
+------------------------------------------------------+------------------------------------------------------+
                                                       |
                                                       v
+-------------------------------------------------------------------------------------------------------------+
|                                        Persistence (data/medici.db)                                         |
|   - Table cpi_history (193 monthly rows)                                                                    |
|   - [NEW] Table policy_rate_history (date PRIMARY KEY, policy_rate REAL, series_code TEXT, updated_at TEXT) |
|   - [NEW] src/persistence/policy_rate_repository.py: PolicyRateRepository                                  |
|   - [NEW] src/sync/policy_rate_sync.py: sync_policy_rate_data() worker                                      |
+------------------------------------------------------+------------------------------------------------------+
                                                       |
                                                       v
+-------------------------------------------------------------------------------------------------------------+
|                                   src/backtest/data_loader.py (HistoricalDataLoader)                        |
|   - Loads policy_rate_history into sorted in-memory array                                                   |
|   - get_policy_rate(as_of_date): Zero look-ahead binary search retrieval (O(log N))                         |
|   - get_policy_rate_series(start_date, end_date): Returns aligned daily r_f(t) array                        |
+------------------------------------------------------+------------------------------------------------------+
                                                       |
                                                       v
+-------------------------------------------------------------------------------------------------------------+
|                                     src/backtest/engine.py & metrics.py                                     |
|   - BacktestEngine:                                                                                         |
|       * Computes daily r_f(t) series for all simulation dates                                               |
|       * Dynamic PPF Cash Accrual: Cash compounds with r_f(t) - expense_drag                                 |
|       * Regime detector: Passes actual historical policy rate on as_of_date                                 |
|   - PerformanceMetrics:                                                                                     |
|       * sharpe_ratio(returns, rf): Supports array-based daily r_f(t) / 252                                  |
|       * sortino_ratio(returns, rf): Supports array-based daily r_f(t) / 252                                 |
+------------------------------------------------------+------------------------------------------------------+
                                                       |
                                                       v
+-------------------------------------------------------------------------------------------------------------+
|                                  src/backtest/optimizer.py (StrategyOptimizer)                              |
|   - New Objectives: "real_return" (res.real_total_return_pct) & "real_cagr" (res.real_cagr * 100)           |
+------------------------------------------------------+------------------------------------------------------+
```

---

## 3. Interface Definitions & Signatures

### 3.1. Database Schema (`policy_rate_history` in `data/medici.db`)

```sql
CREATE TABLE IF NOT EXISTS policy_rate_history (
    date TEXT PRIMARY KEY,               -- 'YYYY-MM-DD'
    policy_rate REAL NOT NULL,           -- e.g. 50.0 (percentage points)
    series_code TEXT NOT NULL,           -- 'TP.KTF17' or 'TP.APIFON4'
    updated_at TEXT NOT NULL             -- ISO timestamp
);

CREATE INDEX IF NOT EXISTS idx_policy_rate_date ON policy_rate_history(date);
```

### 3.2. `PolicyRateRepository` ([`src/persistence/policy_rate_repository.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/persistence/policy_rate_repository.py))

```python
class PolicyRateRepository:
    def __init__(self, db_path: str = "data/medici.db", conn: sqlite3.Connection | None = None) -> None:
        self.db_path = db_path
        self._external_conn = conn
        self._init_db()

    def _init_db(self) -> None:
        """Create policy_rate_history table and index if not exists."""
        ...

    def upsert_batch(self, records: list[dict[str, typing.Any]]) -> int:
        """Batch upsert policy rate records. Returns number of rows inserted/updated."""
        ...

    def get_rate_for_date(self, as_of_date: str) -> float | None:
        """Zero look-ahead query: SELECT policy_rate FROM policy_rate_history WHERE date <= ? ORDER BY date DESC LIMIT 1."""
        ...

    def get_all_ordered(self) -> list[dict[str, typing.Any]]:
        """Retrieve all records sorted chronologically."""
        ...

    def get_rate_series(self, start_date: str, end_date: str) -> dict[str, float]:
        """Returns map of date_str -> policy_rate for date range."""
        ...

    def get_latest_rate(self) -> float | None:
        """Returns most recent published policy rate."""
        ...

    def count(self) -> int:
        """Total records stored."""
        ...
```

### 3.3. `EVDSAdapter` Extension ([`src/market/adapters/evds_adapter.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/adapters/evds_adapter.py))

```python
class EVDSAdapter:
    BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
    CPI_SERIES_CODE = "TP.FG.J0"
    POLICY_RATE_SERIES_CODE = "TP.KTF17"      # TCMB 1-Hafta Repo Faizi
    AOFM_SERIES_CODE = "TP.APIFON4"           # AOFM (Weighted Average Funding Cost)

    def fetch_policy_rate_history(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, typing.Any]]:
        """Fetch daily policy/repo rate time-series from TCMB EVDS.
        
        Returns list of structured dicts:
        [{"date": "YYYY-MM-DD", "policy_rate": 50.0, "series_code": "TP.KTF17"}]
        """
        ...

    def fetch_latest_policy_rate(self) -> Decimal | None:
        """Fetches the latest active policy rate from EVDS."""
        ...
```

### 3.4. `HistoricalDataLoader` Policy Rate Interface ([`src/backtest/data_loader.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/data_loader.py))

```python
class HistoricalDataLoader:
    def __init__(...):
        ...
        self.policy_rate_history: list[tuple[date, float]] = []

    def get_policy_rate(self, as_of_date: date) -> float:
        """Zero look-ahead binary search: returns effective policy rate on as_of_date.
        
        If date is prior to earliest record or DB is empty, falls back to default_risk_free_rate.
        """
        ...

    def get_aligned_policy_rates(self, dates: list[date], default_rate: float = 0.425) -> np.ndarray:
        """Returns 1D array of annualized risk-free rates corresponding to each trading date."""
        ...
```

### 3.5. `PerformanceMetrics` Signature Update ([`src/backtest/metrics.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/metrics.py))

```python
class PerformanceMetrics:
    @staticmethod
    def sharpe_ratio(
        returns: np.ndarray | list[float],
        risk_free_rate: float | np.ndarray = 0.0,
        periods_per_year: int = 252,
    ) -> float:
        """Calculates annualized Sharpe Ratio.
        
        Supports either:
        - Constant scalar risk_free_rate (e.g. 0.50)
        - Aligned 1D numpy array of time-varying risk_free_rate (e.g. [0.085, ..., 0.50])
        """
        ...

    @staticmethod
    def sortino_ratio(
        returns: np.ndarray | list[float],
        risk_free_rate: float | np.ndarray = 0.0,
        periods_per_year: int = 252,
    ) -> float:
        """Calculates annualized Sortino Ratio supporting time-varying hurdle rate arrays."""
        ...
```

### 3.6. `StrategyOptimizer` Objective Additions ([`src/backtest/optimizer.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py))

```python
def _get_objective_score(self, res: BacktestResult | None, objective: str) -> float:
    # ...
    elif objective == "real_return":
        score = float(res.real_total_return_pct) if res.real_total_return_pct is not None else -999.0
    elif objective == "real_cagr":
        score = float(res.real_cagr * 100.0) if res.real_cagr is not None else -999.0
    # ...
```

---

## 4. Test Seams and Acceptance Criteria

| Test ID | Category | Target File | Description & Assertion |
| :--- | :--- | :--- | :--- |
| **AC-PR1** | Unit | `tests/unit/test_evds_policy_rate.py` | Verify `EVDSAdapter.fetch_policy_rate_history` correctly parses EVDS JSON for `TP.KTF17` and handles missing auth gracefully. |
| **AC-PR2** | Unit | `tests/unit/test_policy_rate_repository.py` | Verify `PolicyRateRepository` upsert, ordering, count, and zero look-ahead `get_rate_for_date` behavior. |
| **AC-PR3** | Unit | `tests/unit/test_metrics_dynamic_rf.py` | Verify `PerformanceMetrics.sharpe_ratio` and `sortino_ratio` compute identical excess returns when given an aligned constant array vs scalar, and correct time-weighted returns with time-varying rates. |
| **AC-PR4** | Integration | `tests/integration/test_policy_rate_sync_flow.py` | Verify end-to-end sync worker `policy_rate_sync.py` populates database and `HistoricalDataLoader` serves dynamic rates to `BacktestEngine`. |
| **AC-PR5** | Unit | `tests/unit/test_optimizer_real_return.py` | Verify `StrategyOptimizer` successfully optimizes for `"real_return"` and `"real_cagr"` objectives and ranks candidates accordingly. |
| **AC-PR6** | Integration | `tests/integration/test_backtest_service_dynamic_rate.py` | Verify `BacktestService` resolves live EVDS rate when `req.risk_free_rate` is `None` without hardcoded 37% fallback. |

---

## 5. Migration Plan

1. **Database Table Creation:**
   * The `policy_rate_history` table will be created automatically in `data/medici.db` via `PolicyRateRepository._init_db()`.
   * Existing historical backtest files in `data/backtest_results/` and optimizer files in `data/optimizer_results/` remain 100% valid and unaffected.
2. **Initial Seeding:**
   * Run `sync_policy_rate_data(force_full=True)` to seed historical policy rates from 2018 to the present day into `data/medici.db`.
3. **Scheduler Integration:**
   * Add `sync_policy_rate_data` to [`scheduler.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/scheduler.py) on a daily schedule (e.g. 14:30 TRT following TCMB MPC announcements).

---

## 6. Dependency Analysis

* **External Libraries:** No new packages required (uses existing `httpx`, `numpy`, `sqlite3`, `pydantic`).
* **Internal Affected Modules:**
  * `src/market/adapters/evds_adapter.py`
  * `src/market/adapters/tcmb_adapter.py`
  * `src/market/service.py`
  * `src/persistence/policy_rate_repository.py` [NEW]
  * `src/sync/policy_rate_sync.py` [NEW]
  * `src/backtest/data_loader.py`
  * `src/backtest/engine.py`
  * `src/backtest/metrics.py`
  * `src/backtest/models.py`
  * `src/backtest/optimizer.py`
  * `src/services/backtest.py`
  * `src/dashboard-client/src/components/backtest/BacktestForm.jsx`
  * `src/dashboard-client/src/components/backtest/results/StandardResults.jsx`

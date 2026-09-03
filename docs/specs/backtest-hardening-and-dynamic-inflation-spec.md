# Engineering Specification: Backtest Hardening & Dynamic Inflation System

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md), [ADR 0005](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0005-dynamic-inflation-fetching-and-cpi-deflation.md)  
**Date**: 2026-08-19  

---

## 1. Technical Problem Statement

Medici's backtesting and optimization engine requires three critical architectural enhancements to achieve quantitative industry standards:
1. **Realistic Market Impact for BIST Equities**: The backtest trade simulator implements volume-scaled square-root slippage ($\Delta P \propto \sqrt{\text{order\_val} / \text{volume}}$), but `HistoricalDataLoader.get_volume()` returns a constant `1_000_000.0` placeholder because `PricePoint` and `BISTAdapter` drop daily volume payloads from the Yahoo Finance v8 chart API.
2. **Dynamic Inflation & Real Return Accounting**: The backtest engine and portfolio valuator currently rely on a flat static scalar (e.g. `0.50` annual rate) for real purchasing-power deflation. Multi-year backtests spanning regime shifts (where Turkish CPI swung between 30% and 85%) produce inaccurate Real CAGR and distorted macroeconomic regime detection.
3. **Validation Test Coverage & Modularity**: The backtesting module currently has 53% test coverage (below Medici's 68% threshold), with core validation modules (`walk_forward.py` at 0%, `sensitivity.py` at 0%, `monte_carlo.py` at 23%) lacking automated verification. God functions in `engine.py` and `simulator.py` prevent isolated unit testing of metric calculations and trade execution costs.

---

## 2. Proposed Architecture Changes

```
                      +------------------------------------------+
                      |         TCMB EVDS REST API               |
                      |   (Monthly CPI Series: TP.FG.J0)         |
                      +--------------------+---------------------+
                                           |
                                           v
+------------------+         +----------------------------+
| Yahoo Finance v8 |         |    src/market/adapters/    |
| (Price + Volume) |         |        EVDSAdapter         |
+--------+---------+         +-------------+--------------+
         |                                 |
         v                                 v
+------------------+         +----------------------------+
|   BISTAdapter    |         |     src/persistence/       |
| (PricePoint.vol) |         |    CPIHistoryRepository    |
+--------+---------+         | (SQLite: cpi_history table)|
         |                   +-------------+--------------+
         |                                 |
         +----------------+----------------+
                          |
                          v
         +---------------------------------+
         |    src/backtest/data_loader     |
         |      HistoricalDataLoader       |
         |  - get_volume(symbol, date)     |
         |  - get_cpi_index(target_date)   |
         |  - get_latest_published_cpi(d)  |
         +----------------+----------------+
                          |
                          v
         +---------------------------------+
         |     src/backtest/engine.py      |
         |        BacktestEngine           |
         |  - Deconstruct _generate_report |
         |  - Dynamic CPI Deflation        |
         +----------------+----------------+
                          |
                          v
         +---------------------------------+
         |    src/backtest/simulator.py    |
         |          MockOEMS               |
         |  - Dynamic Volume Slippage      |
         |  - Deconstruct execute_trade    |
         +---------------------------------+
```

### Module Responsibilities:

1. **`src/core/`**:
   - Update `PricePoint` dataclass to include `volume: int | None = None`.
   - Update `AppConfig` to include `evds_api_key: str | None`.
2. **`src/market/`**:
   - `BISTAdapter.get_stock_history()`: Extract `volume` array from Yahoo v8 response alongside `close`, `high`, `low`.
   - `EVDSAdapter`: New HTTP client connecting to `https://evds2.tcmb.gov.tr/service/evds/` with rate-limiting, error handling, and JSON parsing for series `TP.FG.J0`.
3. **`src/persistence/`**:
   - Add SQLite table schema and migration for `cpi_history`.
   - Add `CPIHistoryRepository` with upsert, date range query, and latest-point lookup.
4. **`src/sync/`**:
   - Add periodic sync task `sync_cpi_history` to pull monthly inflation updates on schedule.
5. **`src/backtest/`**:
   - `HistoricalDataLoader`: Store volume series per symbol; query `cpi_history`; implement daily linear interpolation; implement dual-interface access (`get_latest_published_cpi` vs `get_cpi_index`).
   - `BacktestEngine`: Refactor `_generate_report` into modular calculators; calculate real returns from dynamic CPI ratios when `use_dynamic_inflation=True`.
   - `MockOEMS`: Refactor `execute_trade` into discrete components; calculate slippage using actual volume from data loader.
   - `StrategyRules`: Add `get_tunable_params()` method; update optimizer and sensitivity to query parameters dynamically.
   - `MonteCarloValidator`: Extract unified `_run_simulation(sampling_fn)` to eliminate duplication between `shuffle_trades` and `bootstrap_returns`.

---

## 3. Interface & Data Model Definitions

### 3.1. Core Data Models (`src/core/models.py`)

```python
@dataclass
class PricePoint:
    date: date
    price: Decimal
    high: Decimal | None = None
    low: Decimal | None = None
    volume: int | None = None  # New field: daily trading volume (shares/units)
```

### 3.2. CPI Persistence Model (`src/persistence/models.py` & SQL Schema)

```sql
CREATE TABLE IF NOT EXISTS cpi_history (
    year_month TEXT PRIMARY KEY,        -- Format: 'YYYY-MM' (e.g. '2024-01')
    cpi_index REAL NOT NULL,           -- Base index: 2003=100 (e.g. 1850.45)
    yoy_rate REAL,                     -- Annual YoY inflation rate (e.g. 0.6486)
    mom_rate REAL,                     -- Monthly MoM inflation rate (e.g. 0.0453)
    release_date TEXT NOT NULL,        -- Official publication date (e.g. '2024-02-03')
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_cpi_release_date ON cpi_history(release_date);
```

### 3.3. EVDS Adapter Interface (`src/market/adapters/evds_adapter.py`)

```python
class EVDSAdapter:
    """HTTP client for TCMB EVDS (Elektronik Veri Dağıtım Sistemi) REST API."""
    
    BASE_URL = "https://evds2.tcmb.gov.tr/service/evds/"
    CPI_SERIES_CODE = "TP.FG.J0"  -- TÜFE (2003=100)
    
    def __init__(self, api_key: str | None = None, client: httpx.Client | None = None) -> None:
        ...

    def fetch_cpi_history(self, start_date: date, end_date: date) -> list[dict[str, Any]]:
        """
        Fetch monthly CPI index and calculate YoY / MoM rates.
        Returns list of dicts formatted for CPIHistoryRepository insertion.
        """
        ...
```

### 3.4. Backtesting Models (`src/backtest/models.py`)

```python
class BacktestConfig(BaseModel):
    ...
    use_dynamic_inflation: bool = True
    inflation_annual_rate: float = Field(default_factory=get_default_inflation_rate)
    ...


class BacktestRequest(BaseModel):
    ...
    use_dynamic_inflation: bool = True
    inflation_annual_rate: float = 0.50
    ...
```

### 3.5. Data Loader Inflation & Volume Interface (`src/backtest/data_loader.py`)

```python
class HistoricalDataLoader:
    def get_volume(self, asset_code: str, as_of_date: date) -> float:
        """Returns actual volume for asset on date, or 1_000_000.0 fallback if unavailable."""
        ...

    def get_cpi_index(self, as_of_date: date) -> float:
        """Returns linearly interpolated CPI index value for calendar date."""
        ...

    def get_latest_published_cpi(self, as_of_date: date) -> dict[str, float] | None:
        """
        Zero look-ahead query for trading signals.
        Returns most recently published CPI where release_date <= as_of_date.
        """
        ...
```

---

## 4. Test Seams and Acceptance Criteria

### 4.1. Unit Tests (`tests/unit/`)

| Test File | Test Scenarios | Acceptance Criteria |
|:---|:---|:---|
| `test_bist_adapter_volume.py` | Parse Yahoo v8 response containing `quote.volume` | `PricePoint.volume` is populated with exact integer shares. Empty/missing volume defaults to `None`. |
| `test_data_loader_volume.py` | Query volume for BIST equities and TEFAS funds | BIST equities return real volume from history. TEFAS funds return fallback `1_000_000.0`. Missing dates forward-fill cleanly. |
| `test_evds_adapter.py` | Mock EVDS JSON responses for series `TP.FG.J0` | Correctly extracts `UNIXTIME`, `TP_FG_J0`, computes MoM/YoY, handles invalid API key (403), network timeouts. |
| `test_cpi_interpolation.py` | Linear interpolation across month days | Index at start of month = $I_1$, index at end = $I_2$. Daily values increase monotonically without step jumps. |
| `test_look_ahead_inflation.py` | Signal evaluation on Jan 15 vs Feb 4 | On Jan 15, `get_latest_published_cpi()` returns Dec data. On Feb 4, it returns Jan data. Zero leakage. |
| `test_metrics_known_answers.py` | Sharpe, Sortino, Calmar, MaxDD with synthetic vectors | Output matches spreadsheet-verified benchmarks with tolerance $\le 10^{-4}$. |
| `test_walk_forward_execution.py` | Rolling windows across Turkey presets | Train/test windows do not overlap. OOS capital carries forward. WFE is computed accurately. |
| `test_sensitivity_cloning.py` | Execute `SensitivityAnalyzer.analyze_2d` | Base engine `_rules` remain completely unmutated before, during, and after run. |
| `test_monte_carlo_stats.py` | Trade shuffling & bootstrap return simulations | P-value is in range $[0.0, 1.0]$. Confidence intervals bound the median. |

### 4.2. Integration Tests (`tests/integration/`)

| Test File | Test Scenario | Acceptance Criteria |
|:---|:---|:---|
| `test_backtest_dynamic_inflation_flow.py` | Run end-to-end backtest with `use_dynamic_inflation=True` | Generates real return curve matching CPI deflator series. Real CAGR $\neq$ Nominal CAGR. |
| `test_bist_equity_slippage_impact.py` | Execute identical order on high-volume vs low-volume BIST stock | Low-volume stock incurs strictly higher slippage according to $\sqrt{\text{order}/\text{vol}}$. |

---

## 5. Migration Plan

### 5.1. Database Migration
1. Add table `cpi_history` via SQLite schema initialization in `src/persistence/database.py`.
2. Seed initial historical CPI dataset (2010-01 to 2026-01) into `medici.db` via an automated bootstrap script or first-run check.

### 5.2. Environment Configuration
Add to `.env` template:
```bash
# TCMB EVDS API Key for historical macro and CPI inflation series
EVDS_API_KEY=QmEQzNx39d
```

### 5.3. Deployment & Rollback Safety
- **Zero Breaking Schema Changes**: `cpi_history` is an additive table.
- **Fail-Safe Fallback**: If EVDS API key is absent or table is empty, all backtest endpoints gracefully fallback to `inflation_annual_rate=0.50` with a warning log.

---

## 6. Dependency & Impact Analysis

| Affected Component | Inbound Dependencies | Impact & Risk Mitigation |
|:---|:---|:---|
| `PricePoint` model | 97 graph connections | Field addition `volume: int | None = None` has default value, maintaining 100% backwards compatibility with all callers. |
| `HistoricalDataLoader` | `BacktestEngine`, `MockMarketService` | Added helper methods do not alter existing `get_price()` signature. |
| `BacktestEngine` | API routes, Dashboard | Refactoring `_generate_report` maintains the exact same `BacktestResult` return schema. |
| `StrategyRules` | `SignalEngine`, `Optimizer` | Adding `get_tunable_params()` is purely additive. |

---

## 7. Standards Compliance Checklist

- [x] **Package Management**: Uses `uv` for dependency management.
- [x] **Static Typing**: Strict typing with `mypy` (no untyped signatures).
- [x] **Formatting/Linting**: Full compliance with `ruff check` (E, F, I, UP rules).
- [x] **Target Test Coverage**: Elevates `src/backtest` coverage from 53% to $\ge 75\%$ (exceeding 68% threshold).
- [x] **Security**: API key loaded via `AppConfig` from `.env`; parameterized SQL queries.

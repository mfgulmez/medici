# ADR 0005: Dynamic Inflation Fetching (TCMB EVDS) and CPI Deflation

**Status**: Accepted  
**Date**: 2026-08-19  
**Context**: Transitioning Medici's backtesting, valuation, and macro-signal layers from flat static inflation approximations to dynamic historical Consumer Price Index (TÜFE) time-series via TCMB EVDS.

---

## Context

Medici's backtest engine and portfolio valuator previously relied on a static scalar inflation rate (e.g. `0.50` annual inflation) to calculate real purchasing-power returns. In Turkey, annual inflation has fluctuated between 30% and 85% across different historical regimes. Using a static flat percentage across multi-year backtests produces inaccurate real CAGR and misleading macro regime signals.

Official CPI data is published monthly by TÜİK on the 3rd business day of each month and distributed via the **TCMB EVDS** (Elektronik Veri Dağıtım Sistemi) REST API (`evds2.tcmb.gov.tr`).

---

## Decisions

### 1. Data Source & Key Management
* Integrate with TCMB EVDS REST API (`https://evds2.tcmb.gov.tr/service/evds/`) to fetch monthly TÜFE index data (series `TP.FG.J0`).
* Pass the user's `EVDS_API_KEY` securely via environment variable (`EVDS_API_KEY`) and `AppConfig`. Never commit or hardcode API keys.

### 2. Data Representation & Mathematical Deflation
* Store the **raw monthly CPI index (2003=100)** as the canonical ground truth.
* For daily portfolio real value calculations in `HistoricalDataLoader` and `BacktestEngine`, apply **linear daily interpolation** between monthly reference CPI index points.
* Real value at day $t$ relative to start date $t_0$ is computed as:
  $$\text{Real Portfolio Value}(t) = \text{Nominal Value}(t) \times \frac{\text{CPI}(t_0)}{\text{CPI}(t)}$$

### 3. Dedicated SQLite Persistence & Sync Cadence
* Create a dedicated SQLite table `cpi_history` in `medici.db`:
  `cpi_history (year_month TEXT PRIMARY KEY, cpi_index REAL, yoy_rate REAL, mom_rate REAL, release_date DATE, updated_at TIMESTAMP)`
* Initial startup/sync bootstraps history from 2010 to current date.
* Scheduled daily worker sync (`src/sync/`) checks EVDS on the 3rd–5th of each month for new index releases.

### 4. Look-Ahead Bias Prevention & Dual-Interface Access
* Acknowledge the **publication lag**: month $M$'s inflation is announced on day 3 of month $M+1$.
* `HistoricalDataLoader` exposes two distinct interfaces:
  * `get_latest_published_cpi(as_of_date: date)`: Enforces `release_date <= as_of_date` for signal evaluation & regime detection (guarantees zero look-ahead bias).
  * `get_cpi_index(target_date: date)`: Returns the interpolated economic price level for post-hoc equity curve deflation.

### 5. Fallback & User Overrides
* If `use_dynamic_inflation=True` (default when EVDS data is present), the engine uses historical CPI series.
* If user specifies a manual override or if the database is offline/empty, gracefully fall back to the user's `inflation_annual_rate` parameter (default `0.50`).

---

## Consequences

* **Positive**:
  * Backtest Real Return and Real CAGR reflect accurate historical Turkish purchasing power.
  * Macro regime detection accurately identifies positive vs. negative real interest rate environments.
  * Zero look-ahead bias guaranteed by enforcing release-date filters.
  * Local SQLite caching provides sub-millisecond query performance during backtest runs.
* **Negative / Risks**:
  * Adds an external dependency on TCMB EVDS service availability for monthly updates.
  * Handled safely by fail-degraded fallback to scalar inflation rates when offline.

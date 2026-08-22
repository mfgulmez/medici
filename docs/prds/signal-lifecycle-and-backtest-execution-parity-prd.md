# PRD: Signal Lifecycle Management, Point-in-Time Expiry, and Execution Parity

**Document ID:** `PRD-2026-004`  
**Status:** Ready for Review  
**Target Release:** Medici v2.5  
**Author:** AI Pair Programmer / Medici Architecture Team  
**Date:** 2026-08-21  

---

## 1. Problem Statement

Historical backtest runs covering multi-year horizons (e.g., `2023-01-01` to `2026-08-21`) exhibit a severe structural failure: **the Equity Curve and Underwater Drawdown graphs freeze and flatline completely starting in late 2024 (November 25, 2024) through August 2026**. During this 600+ day window, the portfolio executes zero trades, holds 100% idle cash, and maintains a frozen drawdown of $-0.97\%$.

Detailed architectural diagnosis revealed three interconnected root causes:

1. **Permanent Signal Deduplication Lockout (`SignalEngine` State Accumulation):**
   In [`SignalEngine.evaluate()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/engine.py#L94-L153), active signals are retrieved from storage and used to build an `active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}` filter. Because signals have **no Time-To-Live (TTL) or expiration mechanism**, and are only deactivated when an explicit opposing-direction signal occurs, every single strategy rule (`RSI`, `SMA_CROSSOVER`, `BOLLINGER_BAND`, `MACD_CROSSOVER`, `DIP_BUY`) for all 28 BIST equities permanently accumulates in `active_pairs`. By November 2024, **100% of candidate signals are filtered out**, leading to complete "Alpha Starvation".

2. **Backtest-Live OMS Execution Discrepancy:**
   While live trading in [`PortfolioTracker.record_trade()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/tracker.py#L82) calls `self._storage.deactivate_signals_for_asset(asset_code)` upon order execution, [`MockOEMS.execute_trade()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/simulator.py#L640-L750) bypasses this call, meaning even executed trades in the backtest engine fail to clear active signals.

3. **Look-Ahead Bias in State Invalidation:**
   Any naive implementation using `datetime.now()` for signal expiration introduces simulation leakage and look-ahead bias into historical simulations. Expiration must be strictly point-in-time relative to the current simulation date bar ($t$).

---

## 2. Goals and Non-Goals

### Goals
* **G1 (Signal Expiry & TTL Protocol):** Introduce a configurable Point-in-Time Signal Time-To-Live (`signal_ttl_days`, default: 5 business days / bar intervals) in `SignalEngine` so aged, un-acted signals automatically expire and cease blocking future alpha generations.
* **G2 (Execution Parity in Backtesting):** Ensure `MockOEMS.execute_trade()` deactivates active signals for the executed asset code upon order fill, maintaining exact behavioral parity with `PortfolioTracker.record_trade()`.
* **G3 (Point-in-Time Temporal Hygiene):** Anchor all signal age calculations to the evaluation date context ($t$) provided during the backtest step rather than system clock time (`datetime.now(UTC)`).
* **G4 (Full Horizon Trading Continuity):** Restore active trading throughout the entire simulation window (2023 to 2026), eliminating flatlines in Equity Curve and Underwater Drawdown metrics.
* **G5 (Storage & Memory Garbage Collection):** Automatically flag expired signals in `MockStorage` and persistent SQLite storage to prevent unbounded memory growth in long-running backtest sweeps.

### Non-Goals
* Overhauling indicator math (RSI, ATR, Bollinger, MACD algorithms remain unchanged).
* Introducing high-frequency intraday order book matching (daily/EOD bar resolution remains the standard).
* Changing default risk-free rate or dynamic inflation models.

---

## 3. User Stories / Use Cases

| ID | Persona | Story | Value |
| :--- | :--- | :--- | :--- |
| **US-1** | Quantitative Trader | As a quant trader running a 3-year backtest on BIST/TEFAS, I want the strategy to continuously generate signals across the entire date range without freezing in year 2. | Guarantees realistic multi-year performance evaluation, Sharpe ratios, and max drawdown analytics. |
| **US-2** | Portfolio Manager | As a portfolio manager, I want signals to have a bounded lifespan (e.g. 5 days) so that stale market signals do not linger indefinitely or prevent fresh signals when market conditions repeat. | Aligns with active portfolio management principles and alpha decay realities. |
| **US-3** | Algorithmic Developer | As a developer, I want `MockOEMS` in backtest to exhibit identical state transitions to live order routing, including signal deactivation upon trade fill. | Eliminates backtest-to-live divergence and execution mismatches. |
| **US-4** | End User / Dashboard | As a dashboard user, I want the underwater drawdown chart to reflect real market dynamics and portfolio volatility rather than an artificial flat line. | Enhances user trust and provides clear visual risk assessment. |

---

## 4. Technical Requirements & Architecture

### 4.1. Point-in-Time Signal Lifecycle Architecture

```mermaid
sequenceDiagram
    participant Engine as BacktestEngine
    participant DataLoader as HistoricalDataLoader
    participant SignalEngine as SignalEngine
    participant Storage as StoragePort (Mock / SQLite)
    participant OEMS as MockOEMS

    Engine->>DataLoader: Set simulation_end_date = CurrentDate (t)
    Engine->>SignalEngine: evaluate(contexts, as_of_date=t)
    SignalEngine->>Storage: get_active_signals(as_of_date=t, max_age_days=TTL)
    Note over SignalEngine,Storage: Expire signals where (t - created_at) > TTL
    SignalEngine->>SignalEngine: Evaluate rules against active_pairs
    SignalEngine-->>Engine: Return new_signals (Confluenced)
    Engine->>OEMS: execute_trade(...)
    OEMS->>Storage: deactivate_signals_for_asset(asset_code)
    Note over OEMS,Storage: Mark filled signals is_active=False
```

### 4.2. Detailed Module Specifications

#### 1. `SignalEngine` Enhancements ([`src/signals/engine.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/engine.py))
* Add `signal_ttl_days: int = 5` to `SignalEngine.__init__`.
* Update `get_active_signals(self, as_of_date: date | None = None) -> list[Signal]`:
  * If `as_of_date` is supplied (or inferred from context price history), filter out and deactivate signals whose age $(\text{as\_of\_date} - \text{sig.created\_at.date()}).\text{days} > \text{signal\_ttl\_days}$.
  * In live mode, default `as_of_date` to `datetime.now(UTC).date()`.

#### 2. `MockOEMS` Parity Fix ([`src/backtest/simulator.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/simulator.py))
* In `MockOEMS.execute_trade()`, add:
  ```python
  try:
      self.tracker._storage.deactivate_signals_for_asset(asset_code)
  except Exception as e:
      logger.debug(f"Signal deactivation skipped for {asset_code}: {e}")
  ```
* Ensure `MockStorage.deactivate_signals_for_asset(asset_code)` marks matching signals as `is_active = False` in place.

#### 3. `BacktestEngine` Integration ([`src/backtest/engine.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/engine.py))
* Pass `as_of_date=current_date` from `_process_market_event` into `self.signal_engine.evaluate(contexts, as_of_date=current_date)`.

---

## 5. Acceptance Criteria

* [ ] **AC-1 (Zero Flatline in 2023–2026 Backtest):** Running a backtest with standard BIST30 equities from `2023-01-01` to `2026-08-21` must generate trades continuously into Q3 2026 (last trade date within 5 business days of end date).
* [ ] **AC-2 (Trade Volume Scalability):** Total executed trades in the 3.5-year benchmark backtest must increase from 302 to $>1,500$ trades with realistic re-entries.
* [ ] **AC-3 (Dynamic Drawdown):** The Underwater Drawdown series must have zero static flatlines longer than 30 consecutive business days (unless the strategy is explicitly configured in 100% cash mode).
* [ ] **AC-4 (Look-Ahead Bias Isolation):** Automated tests must verify that `get_active_signals(as_of_date=t)` never queries or evaluates signals created at $t+1$.
* [ ] **AC-5 (Backtest-Live Parity Test):** Unit test verifying that `MockOEMS.execute_trade()` calls and executes `deactivate_signals_for_asset()` identically to `PortfolioTracker.record_trade()`.
* [ ] **AC-6 (Test Suite & Lint Pass):** All existing and new unit tests must pass (`pytest tests/unit`), `ruff check .` must report 0 lint errors, and `mypy src` must pass cleanly.

---

## 6. Technical Constraints & Medici Standards

* **Language & Runtime:** Python 3.12, strict type annotations on all new/modified functions.
* **Domain Language:** Comply with `CONTEXT.md` (use BIST, KAP, TEFAS, OEMS, Drawdown terminology).
* **Storage Compatibility:** Ensure backward compatibility with SQLite `signals` schema and in-memory `MockStorage`.

---

## 7. Security & Performance Considerations

* **Performance:** Point-in-Time TTL filtering must operate in $O(N)$ time per evaluation step without introducing database query bottlenecks during optimizer sweeps (e.g. 500-evaluation grid searches).
* **Data Integrity:** Signal deactivation must be idempotent and resilient against missing asset codes or null IDs.

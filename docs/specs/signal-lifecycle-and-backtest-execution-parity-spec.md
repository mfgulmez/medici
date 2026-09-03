# Engineering Specification: Signal Lifecycle Management, Point-in-Time Expiry & Backtest Execution Parity

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related PRD**: [PRD-2026-004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/signal-lifecycle-and-backtest-execution-parity-prd.md)  
**Related ADRs**: [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md), [ADR 0006](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0006-backtest-data-hygiene-and-execution-integrity.md)  
**Date**: 2026-08-21  

---

## 1. Technical Problem Statement

In Medici's event-driven backtesting engine and signal generation layer, long-horizon simulations (e.g. 2023 to 2026) suffer from complete trading paralysis after approximately 450–500 trading days:

1. **Signal Deduplication Deadlock (`src/signals/engine.py`):**
   * [`SignalEngine.evaluate()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/engine.py#L94-L153) checks active signals using `active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}` to avoid duplicate notifications.
   * Because signals in storage have **no Time-To-Live (TTL) or expiration mechanism**, and are only deactivated on explicit opposite-direction signals (`BUY` vs `SELL`), every strategy rule (`RSI`, `SMA_CROSSOVER`, `BOLLINGER_BAND`, `MACD_CROSSOVER`, `DIP_BUY`) for all candidate assets accumulates indefinitely.
   * Once all `(asset_code, signal_type)` pairs enter `active_pairs`, candidate signals are filtered out $100\%$ of the time. This results in **Alpha Starvation**: zero new signals, zero trades, 100% idle cash, and a static, flat underwater drawdown line ($-0.97\%$) across 600+ simulation days.

2. **Execution Parity Discrepancy (`src/backtest/simulator.py`):**
   * In live mode, [`PortfolioTracker.record_trade()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/tracker.py#L82) calls `self._storage.deactivate_signals_for_asset(asset_code)` upon order fill.
   * In backtest mode, [`MockOEMS.execute_trade()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/simulator.py#L640-L750) bypasses `record_trade` and directly modifies holdings and cash without deactivating active signals for the traded asset.

3. **Look-Ahead Bias Risk in Temporal State Management:**
   * Evaluating signal expiration must adhere to strict Point-in-Time hygiene. Using wall-clock time (`datetime.now(UTC)`) leaks future information during historical backtesting. Signal age must be computed strictly relative to the simulation step date ($t$).

---

## 2. Proposed Architecture Changes

```
+----------------------------------------------------------------------------------------------------+
|                                    src/backtest/engine.py                                          |
|                                        BacktestEngine                                              |
|   - Daily Market Step (current_date = t):                                                          |
|       1. DataLoader.simulation_end_date = t                                                        |
|       2. OEMS.process_settlements(t)                                                               |
|       3. SignalEngine.evaluate(contexts, as_of_date=t)  <-- [NEW: Point-in-Time Date Anchor]       |
+--------------------------------------------------+-------------------------------------------------+
                                                   |
                                                   v
+----------------------------------------------------------------------------------------------------+
|                                    src/signals/engine.py                                           |
|                                         SignalEngine                                               |
|   - __init__(signal_ttl_days=5, cooldown_days=5, ...)                                              |
|   - get_active_signals(as_of_date=t, max_age_days=5):                                              |
|       * Purges/deactivates signals where (t - sig.created_at.date()) > TTL                         |
|       * Builds active_pairs ONLY from valid, non-expired active signals                            |
|       * Prevents Alpha Starvation / Deduplication Deadlocks                                        |
+--------------------+----------------------------------------------------+--------------------------+
                     |                                                    |
                     v                                                    v
+------------------------------------+   +-----------------------------------------------------------+
|     src/backtest/simulator.py      |   |               src/persistence/adapters/                   |
|              MockOEMS              |   |                     sqlite_adapter.py                     |
|   - execute_trade():               |   |   - deactivate_signals_for_asset(asset_code):             |
|       * storage.deactivate_signals |   |       * Marks is_active = 0 for traded asset              |
|         for_asset(asset_code)      |   |   - get_signals(active_only=True, as_of_date=t, max_age): |
|       * Matches PortfolioTracker   |   |       * Safe point-in-time active signal querying         |
+------------------------------------+   +-----------------------------------------------------------+
```

---

## 3. Interface Definitions & Signatures

### 3.1. `SignalEngine` ([`src/signals/engine.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/signals/engine.py))

```python
class SignalEngine:
    """Orchestrates signal generation with temporal lifecycle and Point-in-Time TTL management."""

    def __init__(
        self,
        rules: list[IRule] | Any,
        storage: StoragePort,
        cooldown_days: int = 5,
        signal_ttl_days: int = 5,
        confluence_weights: dict[SignalType, float] | None = None,
    ) -> None:
        self._rules = rules.get_rules() if hasattr(rules, "get_rules") else rules
        self._storage = storage
        self.cooldown_days = cooldown_days
        self.signal_ttl_days = signal_ttl_days
        self.confluence_weights = confluence_weights or DEFAULT_CONFLUENCE_WEIGHTS

    def get_active_signals(
        self, as_of_date: date | None = None, max_age_days: int | None = None
    ) -> list[Signal]:
        """
        Retrieve currently active signals filtered by Point-in-Time Time-To-Live (TTL).
        Signals older than max_age_days relative to as_of_date are deactivated.
        """
        ...

    def evaluate(
        self,
        contexts: list[SignalContext],
        market_regime: MarketRegime | None = None,
        as_of_date: date | None = None,
    ) -> list[Signal]:
        """
        Evaluate rules against asset contexts with Point-in-Time date anchoring for TTL.
        """
        ...
```

### 3.2. `MockOEMS` ([`src/backtest/simulator.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/simulator.py))

```python
class MockOEMS:
    def execute_trade(
        self,
        asset_code: str,
        asset_type: AssetType,
        action: TradeAction,
        quantity: Decimal,
        order_type: str = "MARKET",
        limit_price: Decimal | None = None,
        stop_price: Decimal | None = None,
    ) -> Trade | None:
        ...
        # Maintain Backtest-Live Parity: Deactivate signals upon fill
        try:
            self.tracker._storage.deactivate_signals_for_asset(asset_code)
        except Exception as e:
            logger.debug(
                f"[BACKTEST] Signal deactivation skipped for {asset_code}: {e}"
            )
        ...
```

### 3.3. `MockStorage` In-Memory Updates ([`src/backtest/simulator.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/simulator.py))

```python
class MockStorage(StoragePort):
    def deactivate_signals_for_asset(self, asset_code: str) -> None:
        """Mark active signals for asset_code as inactive (idempotent in-place update)."""
        for s in self.signals:
            if getattr(s, "asset_code", None) == asset_code:
                if hasattr(s, "is_active"):
                    s.is_active = False
```

---

## 4. Test Seams and Acceptance Criteria

### 4.1. Unit Test Coverage ([`tests/unit/test_signal_lifecycle.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/tests/unit/test_signal_lifecycle.py))

```python
def test_signal_engine_ttl_expiration():
    """Verify that signals older than signal_ttl_days expire and do not block new signals."""
    ...


def test_mock_oems_deactivates_signals_on_execution():
    """Verify that MockOEMS.execute_trade deactivates active signals for the asset."""
    ...


def test_point_in_time_hygiene_no_future_leakage():
    """Verify that evaluating as_of_date=t does not inspect or leak t+1 data."""
    ...
```

### 4.2. End-to-End Regression Test ([`tests/integration/test_backtest_2023_2026_regression.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/tests/integration/test_backtest_2023_2026_regression.py))

* **Continuous Execution Target:** Running the full multi-asset 2023–2026 backtest must produce continuous trade logs from `2023-01-03` to `2026-08-21`.
* **Zero 30-Day Flatline Rule:** No continuous flatline in daily snapshots lasting $>30$ business days when signals are enabled.
* **Trade Count Benchmark:** Total executed trades across the 3.5-year period must exceed 1,200 trades (previously stuck at 302).

---

## 5. Migration & Deployment Plan

1. **Database Schema:** No schema migrations required; the existing `signals.is_active` column (INTEGER / BOOLEAN) in SQLite supports the state transitions.
2. **Backward Compatibility:** Default parameter `signal_ttl_days=5` preserves existing live trading behavior while instantly resolving backtest state stagnation.
3. **Deployment Sequence:**
   * Step 1: Update `SignalEngine` with Point-in-Time TTL filtering.
   * Step 2: Update `MockOEMS` with `deactivate_signals_for_asset()` call.
   * Step 3: Update `BacktestEngine._process_market_event()` to pass `as_of_date=current_date`.
   * Step 4: Run full regression test suite (`pytest tests/unit tests/integration`).

---

## 6. Dependency & Medici Standards Analysis

* **Linter & Types:** Must pass `uv run ruff check .` and `uv run mypy src`.
* **Coverage Threshold:** Test suite coverage must maintain or exceed the 68% project standard.
* **Domain Abbreviation Standards:** Conform to `BIST`, `KAP`, `TEFAS`, `OEMS`, `Drawdown` terminology per `CONTEXT.md`.

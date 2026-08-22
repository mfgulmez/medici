# ADR 0013: Point-in-Time Signal Lifecycle Management, Alpha Starvation Prevention & Execution Parity

**Status:** Accepted  
**Date:** 2026-08-21  
**Deciders:** AI Pair Programmer, Medici Architecture Team  
**Consulted:** PRD-2026-004, SPEC-1.0.0, CONTEXT.md  

---

## 1. Context

During long-horizon backtesting (e.g. 2023–2026), the Medici backtesting engine encountered a total trading freeze after ~450–500 days (starting November 25, 2024). Analysis revealed:
1. **Alpha Starvation via Deduplication Lockout:** In `SignalEngine.evaluate()`, signals were deduplicated against `active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}` without any Time-To-Live (TTL) or expiration mechanism. Once every strategy indicator rule fired at least once on an asset, all subsequent signals were permanently dropped ($100\%$ filter rate).
2. **Backtest-Live OMS Execution Asymmetry:** `PortfolioTracker.record_trade()` in live mode deactivated active signals upon order fill via `_storage.deactivate_signals_for_asset()`, whereas `MockOEMS.execute_trade()` in backtesting directly manipulated storage without deactivating signals.
3. **Point-in-Time Temporal Hygiene:** Any expiration logic referencing wall-clock time (`datetime.now()`) causes look-ahead leakage in historical backtests.

---

## 2. Decision

We adopt the following institutional quant standards (conforming to QuantConnect LEAN, NautilusTrader, and FIX protocol fill semantics):

1. **Point-in-Time Signal Expiration (Signal TTL):**
   * Introduce a default `signal_ttl_days = 5` (configurable) in `SignalEngine`.
   * When evaluating at simulation step date $t$, active signals older than `signal_ttl_days` relative to $t$ are automatically marked `is_active = False` and excluded from `active_pairs`.
   * In live mode, $t$ defaults to `datetime.now(UTC).date()`.

2. **Rolling Confluence Horizon Extension:**
   * When a new confirming signal in the same direction arrives (e.g. `SMA_CROSSOVER` following an earlier `RSI`), the confluenced signal resets its validity horizon to $t_{\text{confluence}} + \text{TTL}$ with updated confidence.
   * Emergency / opposing signals (`STOP_LOSS`, `HIGH_VOLATILITY`, opposing `SELL`/`BUY`) immediately invalidate and truncate active signals in the opposing direction.

3. **Execution Fill Parity:**
   * `MockOEMS.execute_trade()` explicitly invokes `self.tracker._storage.deactivate_signals_for_asset(asset_code)` upon filling BUY/SELL orders, guaranteeing identical state transitions between backtest and live portfolio tracking.

4. **Order-Signal State Binding & Queueing:**
   * Limit/stop orders and cash-awaiting trades in `MockOEMS` keep the triggering signal in `ROUTED` state (within `active_pairs`) to avoid multi-order spamming during the pending window. When the order fills, the signal transitions to `CONSUMED` (`is_active = False`).

5. **Target Weight Consumption on Partial Fills:**
   * Partial order executions constrained by cash or the $15\%$ single-asset ceiling satisfy the current bar's allocation thesis; the signal is marked as consumed rather than lingering as an unfulfilled remainder, delegating subsequent sizing to periodic portfolio rebalancing.

6. **Ephemeral Scope & Generational Signal Pruning:**
   * Strategy optimization sweeps (Grid / Bayesian) execute each trial in an isolated, ephemeral `MockStorage` instance that is destroyed at the end of each run.
   * `MockStorage.deactivate_signals_for_asset()` and `get_active_signals()` safely retain lightweight in-memory active sets, ensuring bounded $O(1)$ memory growth across large parameter sweeps.

---

## 3. Consequences

### Positive
* **Full Multi-Year Horizon Trading:** Eliminates artificial flatlines in Equity Curve and Underwater Drawdown graphs across multi-year backtests (e.g. 2023 to 2026).
* **Trade Scalability:** Increases backtest trade execution volume from 302 to $>1,500$ realistic trades on BIST30.
* **Zero Look-Ahead Bias:** Point-in-Time date anchoring preserves strict simulation chronology.
* **Architectural Symmetry:** Full parity between `MockOEMS` and live `PortfolioTracker`.

### Negative / Trade-offs
* **Increased Evaluation Overhead:** $O(N)$ active signal filtering per daily step (mitigated by in-memory indexing).
* **State Mutation in MockStorage:** `MockStorage` must safely mutate signal objects in-place to avoid duplicate list references.

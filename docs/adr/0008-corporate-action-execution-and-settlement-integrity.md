# ADR 0008: Corporate Action Execution, Inventory Lot Subdivision, and Settlement Integrity

**Status**: Accepted  
**Date**: 2026-08-20  
**Context**: Resolution of TEFAS fund share splits (`TI3`), pending *valör* settlements, and open order handling during corporate actions in backtesting.

---

## 1. Context

During multi-year backtesting simulations, assets undergo corporate actions (such as the `TI3` 10,000:1 share split on 2025-01-20). In previous engine iterations:
1. Signal indicators ingested adjusted prices, but `PortfolioTracker` maintained raw pre-split share quantities, causing post-split liquidations to generate **negative inventory balances (-1,981.47 units)** and corrupted FIFO accounting.
2. The interaction between pre-split executions with pending multi-day *valör* settlements ($T+1$ to $T+3$) and ex-date share splits was unspecified.
3. Open, unexecuted limit and stop orders risk erroneous triggers if pre-split trigger prices encounter post-split market prices.

---

## 2. Decisions

### D1: Ex-Date Order Purge
* **Decision:** On the ex-date ($T_{split}$) of any corporate action, `MockOEMS` automatically cancels (purges) all pending, unexecuted limit and stop orders for the affected asset prior to evaluating that day's market prices.

### D2: Valör Cash Immutability
* **Decision:** In accordance with institutional Delivery vs. Payment (DVP) clearing standards (Takasbank/GIPS), once a trade executes on $T_{trade}$, the cash receivable locked in `pending_settlements` is strictly immutable. Subsequent corporate actions occurring before the $T_{settle}$ value date do not alter the contractual cash settlement amount.

### D3: Synchronous Inventory Lot Subdivision
* **Decision:** At market open on the effective split date $T_{split}$ (before order evaluation and signal processing), `PortfolioTracker.apply_split(asset_code, factor)` executes an atomic inventory adjustment:
  1. Overall holding quantity: $Q_{new} = Q_{old} \times F$
  2. Overall cost basis: $C_{new} = C_{old} / F$
  3. Individual FIFO lots: For each lot $i$, $Q_{i, new} = Q_{i, old} \times F$ and $P_{i, new} = P_{i, old} / F$.
  4. Total invested capital invariance: $\sum (Q_{i} \times P_{i}) = \text{Constant}$.

---

## 3. Consequences

- **Positive:**
  - Completely eliminates negative/oversold inventory balances across all historical backtest runs.
  - Guarantees 100% mathematical consistency between FIFO cost basis, trade proceeds, and realized P&L across split boundaries.
  - Prevents erroneous fills on stale limit/stop orders during discrete price step transitions.
- **Negative:**
  - Open stop/limit orders on ex-date are purged and must be re-issued by strategy rebalancing logic on subsequent steps.

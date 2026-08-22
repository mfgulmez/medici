# ADR 0009: TEFAS Forward Pricing Execution and Stop-Loss Gap Slippage

**Status**: Accepted  
**Date**: 2026-08-20  
**Context**: Modeling realistic execution mechanics, forward pricing (*ileri fiyatlama*), and overnight gap slippage for TEFAS mutual fund stop-losses in backtesting.

---

## 1. Context

Unlike continuous auction equities on Borsa Istanbul, TEFAS mutual funds execute via daily forward pricing cycles (orders placed before cut-off execute at next-day valuation $T+1$ NAV, and settle at $T+1 + \text{Valör}$).

When an automated risk management trigger (such as a 3.5% trailing stop-loss on variable funds) fires on Day $T$, there is a risk of backtest over-optimism if the simulation fills the order at an idealized synthetic barrier price ($P_{peak} \times 0.965$) rather than simulating actual forward pricing gap slippage.

---

## 2. Decisions

### D1: Strict Forward NAV Execution for TEFAS Stop-Losses
* **Decision:** `MockOEMS` models realistic forward pricing for all TEFAS mutual fund stop-loss exits:
  1. If a trailing stop is breached at Day $T$'s published NAV, a liquidation order is queued for the next execution cycle.
  2. The fill price is the published NAV on Day $T+1$ ($P_{T+1}$), and settlement cash is credited on $T+1 + \text{Valör}$.
  3. Realized gap slippage ($P_{T+1} - P_{stop}$) is explicitly reflected in the trade log and P&L calculations.

### D2: Intraday Approximation for BIST Spot Equities
* **Decision:** For continuous auction BIST equities, stop-losses execute at $\min(\text{StopPrice}, \text{OpenPrice}_{T+1})$ with standard slippage modeling applied.

---

## 3. Consequences

- **Positive:**
  - Prevents backtest over-optimism and look-ahead bias by honoring Turkish SPK forward pricing regulations.
  - Exposes true tail-risk and gap slippage characteristics of TEFAS funds during market stress.
  - Matches live brokerage behavior 1:1.
- **Negative:**
  - Realized stop-loss drawdowns during sharp gap-downs may slightly exceed the nominal 3.5% threshold (e.g. 4.1%).

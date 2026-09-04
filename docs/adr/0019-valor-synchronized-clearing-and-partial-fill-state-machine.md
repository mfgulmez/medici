# ADR 0019: Valör-Synchronized Clearing, Cash Earmarking, and Partial-Fill State Machine

**Status:** Accepted  
**Date:** 2026-09-04  
**Deciders:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Consulted:** PRD-2026-006, ADR 0008, ADR 0009, ADR 0012, ADR 0013, ADR 0018, MiFID II RTS 6/25, CFA GIPS  

---

## 1. Context

In real-world portfolio execution across multi-asset Turkish markets (BIST equities with $T+2$ valör, TEFAS funds with $T+1 \dots T+3$ redemption settlement, and spot FX with $T+0/T+1$), order dispatching and settlement dynamics introduce structural friction:

1. **Valör Mismatch & Overdraft Risk**: Rebalancing or tactical rotation involves selling asset $A$ (e.g., a $T+2$ equity or $T+3$ foreign fund) and buying asset $B$ (e.g., a $T+0$ money market fund or $T+1$ domestic equity). If cash receivables are assumed to be immediately liquid on trade date $T$, cash accounts face settlement overdrafts or incur unauthorized margin loan interest drag.
2. **Partial Fill Ambiguity**: Under liquidity constraints, limit orders or large-basket rebalances may partially execute (e.g., 65% filled, 35% unfilled). Unclear signal lifecycle handling can lead to either duplicate orders on subsequent bars or dangling stale limit orders executing days later at off-market prices.
3. **Execution Failure & Dangling Allocations**: Order rejections, exchange suspensions, or price-collar cancellations can leave reserved cash or signals in orphaned states.

---

## 2. Decisions

In compliance with institutional clearing standards (BIST Settlement Rules, Takasbank Clearing Protocol, MiFID II RTS 6/25), we establish the following architectural rules:

### 2.1. Non-Margin Clearing Invariance & Valör Matching Window
- In standard non-margin accounts, cash receivables from trade date $T$ settling on value date $T+N$ are **strictly earmarked**:
  - Reinvestment buy legs must satisfy $T_{\text{settle\_buy}} \ge T_{\text{settle\_sell}}$, ensuring the purchase settlement date occurs on or after the proceeds settlement date.
  - If a rotation buy requires immediate $T+0$ settlement while the funding sell settles on $T+2$, the buy order is held in the `Valör-Synchronized Order Queue` until the accounting value date matures, preventing overdrafts and margin charges.

### 2.2. Proportional Signal Consumption & Day-Order Invariance
- **State Transition**: Upon partial execution of a routed order:
  - The originating signal transitions immediately from `ROUTED` $\to$ `CONSUMED`.
  - Portfolio holdings and cash ledgers are updated instantly with the filled lot count and realized execution price.
- **Day-Order Invariance**:
  - All simulated and live limit orders default to Day Orders (`DAY`).
  - Any residual unfilled quantity is automatically cancelled at market close ($EOD$). Unfilled residual lots do not persist overnight.
  - On the next market bar/session, `SignalEngine` and `Rebalancer` re-evaluate portfolio drift from fresh state, generating a right-sized fresh order if alpha conviction and risk capacity persist.

### 2.3. Resilient Order Cancellation & Earmark Release
- If an order is rejected, expired, or cancelled prior to fill:
  - The associated signal transitions to `EXPIRED` or `CANCELLED`.
  - Any earmarked cash reservations are released instantaneously back to the available cash pool, ensuring zero orphaned allocation blocks.

---

## 3. Consequences

### Positive
- **Guaranteed Settlement Solvency**: Eliminates settlement overdrafts, interest penalty charges, and unintended leverage in live execution and realistic backtest simulation.
- **Clean Point-in-Time State**: Proportional consumption and Day-Order Invariance eliminate stale overnight limit orders and duplicate signal dispatch.
- **Deterministic Cash Accounting**: Cash reservations and releases are strictly idempotent and auditable.

### Negative / Trade-offs
- Buy orders funded by long-settlement sales (e.g., $T+3$ funds) must wait in the execution queue, introducing minor tracking lag during multi-asset portfolio rotations.

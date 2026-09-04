# ADR 0018: Tactical-Strategic Signal Hierarchy, Order Netting, and Model Circuit Breakers

**Status:** Accepted  
**Date:** 2026-09-04  
**Deciders:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Consulted:** PRD-2026-006, ADR 0012, ADR 0013, ADR 0016, ADR 0017, SR 11-7, MiFID II RTS 25/6/28  

---

## 1. Context

In quantitative portfolio management, live execution bridges two potentially conflicting decision streams:
1. **Strategic Allocation Drift**: Top-down macro asset-class bounds ($W_{\min}, W_{\max}$) computed continuously by `Rebalancer`.
2. **Tactical Alpha Signals**: Bottom-up statistical timing entry/exit signals computed dynamically by `SignalEngine` using the active `StrategyProfile`.

Uncoordinated interaction between these two streams creates three critical institutional vulnerabilities:
1. **Contradictory Leg Churning**: `SignalEngine` issuing a BUY on an asset while `Rebalancer` issues a SELL on the same asset class or ticker, causing fee drag, tax crystallization, and spread destruction.
2. **Over-Allocation & Mandate Breaches**: High-frequency alpha BUY signals expanding portfolio risk beyond SPK / internal asset-class allocation limits ($W > W_{\max}$).
3. **Unsupervised Live Model Decay**: Active models experiencing structural alpha decay or market regime mismatch without automatic degradation safeguards.

---

## 2. Decisions

In alignment with institutional asset management and regulatory standards (MiFID II Best Execution, CFA GIPS, SR 11-7), we formalize the following architectural policies:

### 2.1. Tactical-Strategic Allocation Blending (Hard Risk Mandate)
- Macro asset-class weight bounds ($W_{\min}, W_{\max}$) act as **hard risk constraints**.
- If an asset class is in an **overweight state** ($W > W_{\max}$):
  - Tactical alpha `BUY` signals in that asset class are **suppressed from receiving unallocated cash**.
  - **Within-Class Rotation Funding**: A tactical `BUY` in an overweight class is eligible for execution only if funded by liquidating a lower-ranked holding within the same asset class, maintaining total asset-class weight invariance.
- If an asset class is in an **underweight state** ($W < W_{\min}$):
  - Tactical alpha `BUY` signals receive an execution priority and sizing boost.

### 2.2. Order Netting Basket (Internal Crossing)
- Simultaneous rebalancing orders and tactical alpha orders on the same trading bar are routed through an **Order Netting Basket**:
  - For any given ticker $A$, $\text{Net Order Amount} = \text{Alpha Sizing} + \text{Rebalance Sizing}$.
  - Opposite directional signals on the same ticker net to a single directional residual order ($|\text{Buy} - \text{Sell}|$), eliminating contradictory trade execution, bid-ask spread friction, and exchange transaction fees.

### 2.3. Automated Model Degradation Circuit Breaker (SR 11-7)
- Active strategy profiles are continuously monitored by background telemetry evaluators:
  - If a live active strategy's rolling 20-day realized tracking error exceeds $2\times$ the backtest benchmark, or if live peak-to-trough strategy drawdown exceeds the maximum out-of-sample tolerance:
    - The model automatically trips a **Model Degradation Circuit Breaker**.
    - The profile status transitions from `ACTIVE` $\to$ `ARCHIVED`.
    - Active tactical signals are atomically retired (`is_active = 0`).
    - The engine automatically reverts to baseline preset rules and issues high-priority notification alerts to the user.

---

## 3. Consequences

### Positive
- **Guaranteed Mandate Compliance**: Portfolio will never inadvertently breach statutory or personal asset allocation limits due to aggressive technical alpha signals.
- **Zero Execution Friction Waste**: Internal netting prevents simultaneous buy and sell transactions on the same asset.
- **Fail-Safe Model Governance**: Algorithmic models with alpha decay are decommissioned automatically before generating catastrophic drawdowns.

### Negative / Trade-offs
- High-conviction alpha signals in temporarily overweight sectors must wait for within-class rotation or sector rebalancing before entering.

# ADR 0023: Order Provenance Lineage, Parent-Child Hierarchy, and Internal Netting Attribution

**Status**: Accepted  
**Date**: 2026-09-04  
**Context**: Institutional audit of Medici order lifecycle and regulatory auditability.

---

## 1. Context

In `analysis_results.md` (Gap B4), forensic review of the execution engine identified an architectural break in model provenance:
- While `Signal` stores `strategy_profile_id`, `parameter_hash` (SHA-256), and `trigger_metrics`, the `Order` dataclass in `src/core/models.py` lacked explicit model tracking fields.
- When `OrderNettingBasket` (`src/execution/order_netting.py`) merged tactical alpha and portfolio rebalance orders, provenance was flattened into unstructured text notes (`execution_notes`), violating **MiFID II RTS 25** (clock synchronization & order record-keeping) and **SEC Rule 15c3-5** (pre-trade risk and algorithmic audit trail).

---

## 2. Decisions

### D1: Relational Order Provenance Fields
The `Order` model in `src/core/models.py` shall be extended with first-class relational lineage fields:
- `origin: OrderOrigin`: Enum with values `TACTICAL_ALPHA`, `MODEL_REBALANCE`, `CIRCUIT_BREAKER_EXIT`, `EMERGENCY_STOP`, `NET_CONSOLIDATED`.
- `signal_id: str | None`: Primary key of the originating `Signal`.
- `strategy_profile_id: str | None`: Foreign key to `strategy_profiles`.
- `parameter_hash: str`: Canonical SHA-256 hash of the strategy parameters active at order emission.
- `parent_order_ids: list[str]`: List of constituent parent order IDs when an order is created via netting or decomposition.

### D2: Pro-Rata Attribution with Internal Crossing Savings
When `OrderNettingBasket` consolidates opposing or additive orders:
1. The resulting synthetic net order shall reference the IDs of all constituent orders in `parent_order_ids`.
2. The internal crossed portion ($Q_{\text{cross}} = \min(Q_{\text{buy}}, Q_{\text{sell}})$) executes virtually at mid-market reference price with **Zero Market Impact Slippage** and **Zero Commission**.
3. The remaining net residual order executed in the market shall allocate realized market impact and exchange fees proportionally back to constituent parents based on gross nominal contribution:
   $$w_i = \frac{\text{Gross Amount}_i}{\sum \text{Gross Amount}_k}$$
4. Both tactical alpha and rebalancing ledgers receive explicit attribution credit for transaction costs saved via internal crossing.

---

## 3. Consequences

### Positive
- Enforces full MiFID II RTS 25 audit compliance from initial quantitative signal through execution fill.
- Enables precise Transaction Cost Analysis (TCA) and performance decomposition (pure signal alpha vs rebalance drag vs crossing efficiency).
- Eliminates ambiguous string parsing from downstream reporting and accounting.

### Negative / Trade-offs
- Modifies the core `Order` dataclass, requiring schema migration in any persistent order tables and updates to mock fixtures in unit tests.

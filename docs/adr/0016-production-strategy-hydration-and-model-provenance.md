# ADR 0016: Production Strategy Hydration, Tiered Cache Coherence & Model Provenance

**Status:** Accepted  
**Date:** 2026-09-04  
**Deciders:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Consulted:** PRD-2026-006, ADR 0003, ADR 0013, ADR 0014  

---

## 1. Context

An architectural audit of Medici's live signal generation pipeline revealed a critical decoupling between the **Model Registry** (`strategy_profiles` table) and the **Live Production Runtime** (`SignalEngine`, `MediciScheduler`, `src/worker.py`):
1. **Disconnected Composition Root**: `SignalEngine` in `main.py` was instantiated with static configuration rules (`StrategyRules`) without dependency injection of `DatabaseStrategyProfileProvider`.
2. **Static Evaluation Loop**: `SignalEngine.evaluate()` evaluated static rules directly rather than dynamically resolving active indicator parameters by asset taxonomy (`AssetTaxonomy`).
3. **Ambiguous Lifecycle Boundary**: Staged strategy models (`STAGED`) lacked formal boundary guarantees isolating them from live trading recommendations.
4. **Missing Signal Model Provenance**: Live signals stored in SQLite lacked metadata linking each generated recommendation to its governing `strategy_profile_id` and parameter set.

---

## 2. Decisions

We adopt the following institutional quant standards across the live signal runtime:

### 2.1. Dynamic Taxonomy Hydration & Fail-Safe Fallback
- `SignalEngine` accepts a `StrategyProfileProvider` port (`DatabaseStrategyProfileProvider`).
- During `SignalEngine.evaluate(contexts)`, each `SignalContext` is classified via `TaxonomyRegistry.get(ctx.asset_code)` into its corresponding `AssetTaxonomy` cluster (`BIST_EQUITY`, `TEFAS_VARIABLE`, `DEFENSIVE_MACRO`, `COMMODITY_METALS`, `TEFAS_MONEY_MARKET`).
- The engine dynamically hydrates indicator parameters (`rsi_oversold`, `dip_buy_atr_multiplier`, `profit_take_atr_multiplier`, `profit_take_ratio`, `trailing_stop_atr_multiplier`, `sma_short`, `sma_long`, `cooldown_days`) from the `ACTIVE` profile for that taxonomy.
- **Fail-Safe Fallback**: If no `ACTIVE` profile exists in storage, the system gracefully falls back to `STANDARD_TAXONOMY_PRESETS` with structured audit warning logging.

### 2.2. Strict Shadow-Production Boundary Isolation
- Models in `STAGED` status are strictly confined to the **Shadow Trading Layer** (`ShadowTradingService`) and execute exclusively in virtual telemetry ledgers (`shadow_snapshots`, `shadow_trades`).
- Live signal endpoints (`/api/signals`), alert notifications (`NotificationService`), and live scheduler cycles (`evaluate_signals`) consume **strictly `ACTIVE` profiles**.

### 2.3. Tiered Cache Coherence (Event-Driven + 60s Bounded Staleness)
- `DatabaseStrategyProfileProvider` maintains an in-memory cache (`self._cache`) for sub-millisecond parameter retrieval.
- **Synchronous Invalidation**: Profile activation (`POST /api/strategies/activate/{id}`) and rollback (`POST /api/strategies/rollback/{tax}`) instantly invoke `clear_cache()` in the API process.
- **Bounded Staleness TTL**: A 60-second TTL is enforced on in-memory cached profiles to guarantee multi-process coherence across independent ARQ worker and scheduler processes without I/O bottleneck.

### 2.4. Emergency Rule Invariance
- Circuit breaker rules (`SignalType.STOP_LOSS`, `SignalType.HIGH_VOLATILITY`) remain **non-bypassable** and evaluate in Pass 1 with absolute priority. User strategy overrides can never disable safety risk limits.

### 2.5. Signal Model Provenance & Auditability
- Emitted `Signal` records store `strategy_profile_id` in their metadata payload, binding every live recommendation directly to its active Model Registry profile and source optimization study.

---

## 3. Consequences

### Positive
- **Zero Config Drift**: Changes promoted in the Model Registry immediately govern live signal generation without server restarts.
- **Taxonomy Optimization**: Each asset class trades under its empirically validated plateau parameters rather than a one-size-fits-all static configuration.
- **Regulatory Audit Trail**: Complete transparency connecting generated signals to source backtests and activation timestamps.
- **Fault Tolerance**: Automatic fallback to standard presets prevents downtime even under database corruption.

### Negative / Trade-offs
- Slight increase in per-bar memory allocations for dynamically hydrated rule sets (mitigated by in-memory caching).

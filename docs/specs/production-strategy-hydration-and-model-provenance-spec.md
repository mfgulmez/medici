# Engineering Specification: Production Strategy Hydration, Tiered Cache Coherence & Signal Provenance

## 1. Technical Problem Statement

Medici provides Bayesian quantitative optimization and a Model Registry (`strategy_profiles` table) with a 3-stage lifecycle (`RESEARCH` $\to$ `STAGED` $\to$ `ACTIVE`). However, an architectural audit of the live runtime revealed four critical decoupling issues:
1. **Disconnected Composition Root**: In `main.py`, `SignalEngine` is instantiated with static fallback parameters (`StrategyRules`) without dependency injection of `DatabaseStrategyProfileProvider`.
2. **Static Rule Evaluation**: `SignalEngine.evaluate(contexts)` iterates across static pre-compiled `self._rules` without resolving active strategy parameters by asset taxonomy cluster (`AssetTaxonomy`).
3. **Lifecycle Boundary Violation**: Staged models (`STAGED`) lacked deterministic boundary isolation separating them from live signal emission and execution recommendations.
4. **Lack of Signal Model Provenance**: `Signal` records stored in persistence lacked audit metadata linking each trade recommendation to the active `strategy_profile_id` and source optimization study.

This specification provides the engineering implementation to dynamically hydrate live strategy profiles, enforce tiered cache coherence, isolate staged shadow models, and stamp complete model provenance on all generated trading signals.

---

## 2. Proposed Architecture Changes

```mermaid
flowchart TD
    subgraph ModelRegistry ["Model Registry & Strategy Lifecycle"]
        OptStore[OptimizerResultStore] -->|Promote Study| StratService[StrategyProfileService]
        StratService --> StratRepo[(SQLite: strategy_profiles)]
        StratService -->|Synchronous Invalidate| StratCache[In-Memory Cache (60s TTL)]
    end

    subgraph ShadowLayer ["Shadow Trading (Canary Incubation)"]
        StratRepo -->|STAGED Profiles| ShadowService[ShadowTradingService]
        LiveMkt[MarketService] --> ShadowService
        ShadowService --> ShadowRepo[(SQLite: shadow_snapshots, shadow_trades)]
        ShadowService --> DriftTelemetry[Tracking Error & Drift Report]
    end

    subgraph ProductionExecutionLayer ["Live Production Signal Engine"]
        StratCache --> StratProvider[DatabaseStrategyProfileProvider]
        StratProvider --> LiveSignalEngine[SignalEngine.evaluate]
        TaxRegistry[TaxonomyRegistry] -->|Resolve Cluster| LiveSignalEngine
        LiveSignalEngine --> Pass1[Pass 1: Emergency Circuit Breakers]
        LiveSignalEngine --> Pass2[Pass 2: Hydrated Strategy Rules]
        Pass2 --> ConfluenceCalc[Confluence & Signal Stamping]
        ConfluenceCalc --> StampedSignal[(SQLite: signals with strategy_profile_id)]
    end
```

### Module Changes:

1. **`src/signals/profile_provider.py`**:
   - Enhance `DatabaseStrategyProfileProvider` with:
     - 60-second bounded staleness TTL on in-memory cached profiles (`self._cache_timestamps: dict[AssetTaxonomy, float]`).
     - Explicit thread-safe `clear_cache()` and `invalidate_taxonomy(taxonomy: AssetTaxonomy)`.
     - Structured audit logging on fallback to baseline preset (`STANDARD_TAXONOMY_PRESETS`).

2. **`src/signals/engine.py`**:
   - Update `SignalEngine.evaluate(contexts, ...)`:
     - Map each `SignalContext` to `AssetTaxonomy` via `TaxonomyRegistry.classify(ctx.asset_code)` and `MarketUniverseProvider`.
     - Dynamically retrieve and hydrate `StrategyRules` for that taxonomy using `self.get_rules_for_taxonomy(taxonomy)`.
     - Pass 1: Evaluate immutable emergency rules (`SignalType.STOP_LOSS`, `SignalType.HIGH_VOLATILITY`).
     - Pass 2: Evaluate dynamically hydrated entry and exit rules (`RSI`, `DIP_BUY`, `PROFIT_TAKE`, `SMA_CROSSOVER`, `MACD`, `BOLLINGER`).
     - Confluence stage: Stamp `strategy_profile_id` into `Signal.details` or metadata field.

3. **`src/core/models.py`**:
   - Add optional `strategy_profile_id: str | None = None` to `Signal` model and database persistence layer.

4. **`main.py` (Composition Root)**:
   - Instantiate `StrategyProfileRepository(storage.adapter)` and `DatabaseStrategyProfileProvider(strategy_repo)`.
   - Inject `profile_provider` into `SignalEngine` initialization.
   - Attach `strategy_profile_provider` to `app.state`.

5. **`src/services/strategies.py` & `src/dashboard/routes/strategies.py`**:
   - In `activate_profile` and `rollback_profile`, invoke `profile_provider.clear_cache()` to ensure instant sub-millisecond invalidation across the API runtime.

6. **`scheduler.py` & `src/worker.py`**:
   - Ensure `evaluate_signals()` runs against the dynamically hydrated `SignalEngine`.

---

## 3. Interface Definitions

### A. Extended Domain Model (`src/core/models.py`)

```python
@dataclass
class Signal:
    signal_type: SignalType
    asset_code: str
    action: TradeAction
    confidence: int
    message: str
    created_at: datetime
    is_active: bool = True
    id: str | None = None
    strategy_profile_id: str | None = None
```

### B. Strategy Profile Provider Interface (`src/signals/profile_provider.py`)

```python
class DatabaseStrategyProfileProvider(StrategyProfileProvider):
    def __init__(
        self,
        repository: StrategyProfileRepository,
        cache_ttl_seconds: float = 60.0,
    ):
        self.repository = repository
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: dict[AssetTaxonomy, StrategyProfile] = {}
        self._cache_timestamps: dict[AssetTaxonomy, float] = {}

    def get_profile_for_taxonomy(
        self, taxonomy: AssetTaxonomy
    ) -> StrategyProfile:
        """Fetch active strategy profile for taxonomy with TTL-aware caching and preset fallback."""
        ...

    def clear_cache(self) -> None:
        """Atomically clear cached profiles."""
        self._cache.clear()
        self._cache_timestamps.clear()

    def invalidate_taxonomy(self, taxonomy: AssetTaxonomy) -> None:
        """Invalidate cache for specific taxonomy."""
        self._cache.pop(taxonomy, None)
        self._cache_timestamps.pop(taxonomy, None)
```

### C. Signal Engine Dynamic Evaluation Signature (`src/signals/engine.py`)

```python
class SignalEngine:
    def __init__(
        self,
        rules: list[IRule] | Any,
        storage: StoragePort,
        cooldown_days: int = 5,
        signal_ttl_days: int = 5,
        confluence_weights: dict[SignalType, float] | None = None,
        profile_provider: StrategyProfileProvider | None = None,
    ):
        ...

    def get_taxonomy_for_asset(self, asset_code: str) -> AssetTaxonomy:
        """Map asset code to AssetTaxonomy enum via TaxonomyRegistry."""
        ...

    def evaluate(
        self,
        contexts: list[SignalContext],
        market_regime: MarketRegime | None = None,
        as_of_date: Any | None = None,
    ) -> list[Signal]:
        """Evaluates asset contexts using dynamically hydrated active profile rules."""
        ...
```

---

## 4. Test Seams and Acceptance Criteria

### Unit Tests (`tests/unit/`)
1. **`test_dynamic_strategy_hydration_live.py`**:
   - Verify `SignalEngine.evaluate()` resolves BIST-30 asset using active `BIST_EQUITY` profile and TEFAS variable asset using active `TEFAS_VARIABLE` profile.
   - Verify unconfigured taxonomy gracefully falls back to `STANDARD_TAXONOMY_PRESETS` without throwing.
2. **`test_profile_provider_ttl_and_invalidation.py`**:
   - Verify `clear_cache()` forces database re-fetch on next query.
   - Verify cache expires after `cache_ttl_seconds = 60.0`.
3. **`test_shadow_boundary_isolation.py`**:
   - Verify `STAGED` profiles are never consumed by `SignalEngine.evaluate()`.
   - Verify `ShadowTradingService.run_shadow_cycle()` consumes all `STAGED` profiles.
4. **`test_signal_provenance_stamping.py`**:
   - Verify generated signals have `strategy_profile_id` populated in SQLite and model.

### Integration Tests (`tests/integration/`)
1. **`test_strategy_activation_to_signal_pipeline.py`**:
   - End-to-end integration test:
     1. Promote study $\to$ `STAGED`. Verify no live signals change.
     2. Activate profile $\to$ `ACTIVE`. Verify cache invalidates.
     3. Run `evaluate_signals()`. Verify new signals are generated using the activated parameters with matching `strategy_profile_id`.
     4. Rollback profile $\to$ verify previous parameters are instantly restored.

### Performance & Chaos Tests (`tests/performance/`, `tests/chaos/`)
1. **`test_strategy_hydration_latency.py`**:
   - Benchmark 1,000 signal evaluations across 50 assets: total runtime $< 50\text{ms}$ ($<1\text{ms}$ per asset).
2. **`test_resilient_db_outage_fallback.py`**:
   - Mock SQLite disconnection during `evaluate()`: verify engine falls back to `STANDARD_TAXONOMY_PRESETS` without unhandled exception.

---

## 5. Migration Plan

1. **Database Schema**:
   - SQLite migration 009 adds `strategy_profile_id TEXT` column to `signals` table (`ALTER TABLE signals ADD COLUMN strategy_profile_id TEXT`).
   - SQLite `save_signal` and `_row_to_signal` updated with backward compatibility for `NULL` legacy signals.
2. **Deployment**:
   - Backward compatible: If `strategy_profiles` is empty or no profile is active, default behavior matches previous `STANDARD_TAXONOMY_PRESETS`.
   - Zero downtime, zero breaking API contract changes.

---

## 6. Dependency Analysis

- **Internal Modules**:
  - `src/signals/engine.py`
  - `src/signals/profile_provider.py`
  - `src/persistence/adapters/sqlite_adapter.py`
  - `src/services/strategies.py`
  - `src/dashboard/routes/strategies.py`
  - `main.py`
  - `scheduler.py`
  - `src/worker.py`
- **External Dependencies**: No new external dependencies.
- **Code Standards**:
  - Strict Python 3.12+ type annotations (`0` type ignore suppressions).
  - Code formatting enforced via `ruff check` and `ruff format`.
  - Test execution managed via `uv run pytest`.

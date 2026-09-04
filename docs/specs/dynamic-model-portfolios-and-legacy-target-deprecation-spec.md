# Engineering Specification: Dynamic Model Portfolios and Legacy Target Deprecation

**Document Version:** 1.0.0  
**Status:** Draft / Ready for Implementation  
**Related ADR:** [ADR 0021: Dynamic Model Portfolios and Legacy Target Deprecation](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0021-dynamic-model-portfolios-and-legacy-target-deprecation.md)  
**Related Standards:** ADR 0012 (HRP & Dynamic Universes), ADR 0017 (Signal Retirement), ADR 0018 (Tactical-Strategic Blending), ADR 0019 (Valör Clearing), ADR 0020 (Model Auditability)  

---

## 1. Technical Problem Statement

In the legacy implementation of Medici, Strategic Asset Allocation (SAA) targets were hardcoded in `src/core/config.py` via `default_regime_targets`, specifying static fund tickers (`TIV (30%)`, `TIE (30%)`, `AFA (20%)`, `GLD (10%)`).

This creates three critical operational and architectural defects:
1. **Spurious Drift Signals & Dashboard Clutter**: Whenever a user trades individual BIST equities, custom TEFAS funds, or modernized asset taxonomies, [`Rebalancer.generate_rebalance_orders()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/rebalancer.py) calculates $0.00\%$ holdings for `TIE`, `AFA`, and `GLD` and continuously generates synthetic `BUY` drift orders (`Weight 0.00% below min 20.00%`), obscuring valid technical alpha signals.
2. **Coupling Violation of SAA and Source Code**: Asset management standards (BlackRock Aladdin, SimCorp Dimension, CFA SAA/TAA) mandate that policy benchmarks and model portfolios must be **versioned, user-configured, or quantitative-optimizer-derived data artifacts**, never static code constants.
3. **Absence of a 1-Click Optimizer-to-Policy Bridge**: While the **Portfolio Weight Optimizer** ([`StrategyOptimizer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/allocator.py)) generates mathematically rigorous Hierarchical Risk Parity (HRP) and Core-Satellite asset allocations, there is no persistent relational entity to store, version, and activate these optimized weights as the live rebalancing policy.

---

## 2. Proposed Architecture Changes

```mermaid
graph TD
    subgraph UI_Layer [Frontend: Dashboard Client]
        OptimizerUI["Portfolio Weight Optimizer (HRP / Core-Satellite)"] -->|1-Click Save / Activate| MPRoute["POST /api/portfolio/model-portfolios/activate"]
        ActiveSignalsWidget["Active Signals Widget"] -->|Renders 0 Phantom Signals| SAAFeed["GET /api/signals"]
    end

    subgraph Service_Layer [Backend Services & Engine]
        MPRoute --> MPService["Portfolio & Strategy Service"]
        MPService --> MPRepo["ModelPortfolioRepository"]
        MPRepo --> SQLite["SQLite: model_portfolios table"]
        
        MPService --> DynamicRebalancer["Rebalancer (Dynamic Targets)"]
        DynamicRebalancer -->|Active MP Exists| RebalOrders["⚖️ Genuine Rebalance Orders"]
        DynamicRebalancer -->|No Active MP (Zero-State)| EmptyOrders["Empty List [] (Zero Drift Invariance)"]
        
        SignalEngine["SignalEngine (Active Tactical Models)"] --> TacticalSignals["💡 Tactical Alpha Signals"]
        
        RebalOrders --> Blender["TacticalStrategicBlender"]
        TacticalSignals --> Blender
        Blender --> Netting["OrderNettingBasket"]
    end
```

### 2.1. Core Models (`src/core/models.py`)
- Define [`ModelPortfolio`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/models.py) entity:
  ```python
  @dataclass
  class ModelPortfolio:
      id: str
      name: str
      source_study_id: str | None = None
      taxonomy_bounds: dict[str, dict[str, float]] = field(default_factory=dict)
      asset_weights: dict[str, dict[str, Any]] = field(default_factory=dict)
      rebalance_drift_threshold: float = 0.05
      is_active: bool = False
      created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
      updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
  ```

### 2.2. Configuration Deprecation (`src/core/config.py`)
- Deprecate `default_regime_targets()`.
- Set `PortfolioConfig.regime_targets` default factory to an empty dictionary `{}`.
- Remove hardcoded ticker defaults from `AppConfig` and fallback loaders.

### 2.3. Persistence & Database Migration (`src/persistence/`)
- **SQL Migration**: `src/persistence/migrations/011_model_portfolios.sql`:
  ```sql
  CREATE TABLE IF NOT EXISTS model_portfolios (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      source_study_id TEXT,
      taxonomy_bounds TEXT NOT NULL,
      asset_weights TEXT NOT NULL,
      rebalance_drift_threshold REAL NOT NULL DEFAULT 0.05,
      is_active INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
  );

  CREATE INDEX IF NOT EXISTS idx_model_portfolios_active ON model_portfolios(is_active);
  ```
- **SQLite Adapter**: Add CRUD methods in `SQLiteAdapter` for `model_portfolios`.
- **Repository**: Implement `ModelPortfolioRepository` in `src/persistence/model_portfolio_repository.py`.

### 2.4. Dynamic Rebalancer & Zero-State Drift Invariance (`src/portfolio/rebalancer.py`)
- Refactor [`Rebalancer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/rebalancer.py):
  - Injects `ModelPortfolio | None`.
  - When `model_portfolio` is `None` or has empty `asset_weights`:
    - `check_drift()` returns `{}`.
    - `generate_rebalance_orders()` returns `[]` (**Zero-State Drift Invariance**).
  - When `model_portfolio` is active:
    - Calculates drift strictly against the active Model Portfolio's target bounds and drift threshold.

### 2.5. Tactical-Strategic Allocation Blender Integration (`src/portfolio/allocator.py`)
- Update [`TacticalStrategicBlender`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/allocator.py#L322-L408) to dynamically extract `taxonomy_bounds` from the active `ModelPortfolio`.
- Add export method to `StrategyOptimizer` to convert HRP / Capped HRP / Core-Satellite results into a valid `ModelPortfolio` payload.

### 2.6. API & Dashboard Route Layer (`src/dashboard/`)
- Add routes in `src/dashboard/routes/portfolio.py`:
  - `GET /api/portfolio/model-portfolios`: List all saved model portfolios.
  - `POST /api/portfolio/model-portfolios`: Create a new model portfolio.
  - `GET /api/portfolio/model-portfolios/active`: Fetch the currently active policy benchmark.
  - `POST /api/portfolio/model-portfolios/{portfolio_id}/activate`: Atomically activate a model portfolio as the live rebalancing policy.
  - `DELETE /api/portfolio/model-portfolios/{portfolio_id}`: Remove a model portfolio.

### 2.7. Frontend UI Integration (`src/dashboard-client/`)
- **Active Signals View**: `ActiveSignals.tsx` renders clean state with zero false drift cards when no model portfolio is active.
- **Portfolio Settings / Optimization Tab**: Adds 1-click **"Set as Active Policy Model"** button to the Portfolio Weight Optimization card.

---

## 3. Interface Definitions

### 3.1. Data Models (Pydantic / FastAPI Schemas)

```python
class ModelPortfolioItemSchema(BaseModel):
    asset_code: str
    target_weight: float
    min_weight: float
    max_weight: float
    asset_type: str


class ModelPortfolioCreateRequest(BaseModel):
    name: str
    source_study_id: str | None = None
    taxonomy_bounds: dict[str, dict[str, float]] = {}
    asset_weights: dict[str, ModelPortfolioItemSchema]
    rebalance_drift_threshold: float = Field(default=0.05, ge=0.01, le=0.50)
    activate_now: bool = False


class ModelPortfolioResponse(BaseModel):
    id: str
    name: str
    source_study_id: str | None
    taxonomy_bounds: dict[str, dict[str, float]]
    asset_weights: dict[str, dict[str, Any]]
    rebalance_drift_threshold: float
    is_active: bool
    created_at: str
    updated_at: str


class ModelPortfolioListResponse(BaseModel):
    portfolios: list[ModelPortfolioResponse]
    active_portfolio: ModelPortfolioResponse | None
```

### 3.2. Repository Interface

```python
class ModelPortfolioRepository:
    def save(self, portfolio: ModelPortfolio) -> None: ...
    def get_by_id(self, portfolio_id: str) -> ModelPortfolio | None: ...
    def get_active(self) -> ModelPortfolio | None: ...
    def list_all(self) -> list[ModelPortfolio]: ...
    def activate(self, portfolio_id: str) -> bool: ...
    def deactivate_all(self) -> None: ...
    def delete(self, portfolio_id: str) -> bool: ...
```

---

## 4. Test Seams and Acceptance Criteria

### 4.1. Unit Tests (`tests/unit/`)
1. **`test_model_portfolio_repository.py`**:
   - Verify CRUD operations, JSON serialization of taxonomy and asset weights.
   - Verify atomic activation (activating Portfolio B automatically sets `is_active = 0` on Portfolio A).
2. **`test_dynamic_rebalancer_zero_state.py`**:
   - Verify that an empty/unconfigured portfolio emits zero rebalance orders.
   - Verify that activating a Model Portfolio with `TIE (40%)` and `GLD (20%)` emits rebalance orders only for those specified assets upon drift.
   - Verify that non-model assets in the same taxonomy are respected without false sell orders.
3. **`test_optimizer_to_model_portfolio_export.py`**:
   - Verify that HRP / Core-Satellite optimization results map losslessly into `ModelPortfolioCreateRequest`.

### 4.2. Integration Tests (`tests/integration/`)
1. **`test_model_portfolio_api_lifecycle.py`**:
   - Full flow: create model portfolio via REST API $\to$ activate $\to$ query `/api/signals` to observe genuine rebalance orders $\to$ deactivate $\to$ verify zero synthetic signals.

### 4.3. Acceptance Criteria
- [x] Zero hardcoded fund tickers in `src/core/config.py`.
- [x] Unconfigured portfolios produce 0 false rebalance cards on the dashboard.
- [x] Active model portfolios properly govern the `TacticalStrategicBlender` macro limits.
- [x] Full test suite $\ge 68\%$ coverage, Ruff format/lint clean, Mypy typecheck clean, Vitest 100% clean.

---

## 5. Migration Plan

1. **Step 1: Database Migration**: Deploy `011_model_portfolios.sql` via SQLite schema migration runner.
2. **Step 2: Configuration Fallback**: If an existing user has custom `portfolio.regime_targets` in `config.json`, migrate them into a `legacy_imported_portfolio` record in `model_portfolios` upon first startup.
3. **Step 3: Service Binding**: Bind `ModelPortfolioRepository` to `SignalsService` and `PortfolioService`.

---

## 6. Dependency Analysis

| Module | Impact / Changes Required |
| :--- | :--- |
| `src/core/models.py` | Add `ModelPortfolio` model. |
| `src/core/config.py` | Deprecate `default_regime_targets`. |
| `src/persistence/` | Add migration `011` and `ModelPortfolioRepository`. |
| `src/portfolio/rebalancer.py` | Inject dynamic `ModelPortfolio`, support zero-state invariance. |
| `src/services/signals.py` | Source rebalance orders from active `ModelPortfolio`. |
| `src/dashboard/routes/portfolio.py` | Add Model Portfolio REST API endpoints. |
| `src/dashboard-client/` | Render clean active signals without phantom drift. |

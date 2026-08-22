# PRD: Dynamic Universe Selection, Standardized Baskets, and Portfolio Optimization Engine

**Document ID:** `PRD-2026-003`  
**Status:** In Review  
**Target Release:** Medici v2.5  
**Author:** AI Pair Programmer / Medici Architecture Team  
**Date:** 2026-08-20  

---

## 1. Problem Statement

A quantitative architecture inspection of the backtesting and optimization engine in `src/backtest/`, `src/portfolio/`, and `src/dashboard-client/` revealed structural limitations in how assets and universes are defined and managed:

1. **Hardcoded Asset Universes Across UI & Backend:**
   * In [`BacktestForm.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.jsx), `funds_to_trade` defaults to a hardcoded 2-fund array (`MAC`, `TCD`), and the dropdown search is pre-seeded with an arbitrary list of 15 assets.
   * In [`models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py), benchmark funds (`BENCHMARK_FUNDS`) are hardcoded to 9 specific TEFAS funds.
   * Users cannot execute backtests or optimization studies over standard market baskets (e.g., *BIST-30*, *TEFAS Hisse Senedi Yoğun*, *TEFAS Değişken Fonlar*) without manually looking up and typing individual ticker codes.

2. **Severe Survivorship and Selection Bias:**
   * Backtesting against a static list of today's high-performing funds (e.g., `MAC`, `TCD`, `THYAO`) over multi-year windows (2023–2026) produces unrealistic backtest returns because liquidated, merged, or underperforming historical assets are excluded from the test universe.
   * The system lacks a **Point-in-Time Universe** mechanism that dynamically determines which assets were active and eligible on historical date $T$.

3. **Tight Coupling and Hardcoded String Classifications:**
   * [`TaxonomyRegistry`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/taxonomy.py) and [`RiskManager`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/risk_manager.py) rely on static string checks (e.g., `if asset_code in ("TI3", "TCD", "IPB", "TTE"):`) rather than inspecting dynamic fund umbrella types (*şemsiye fon türü*) or BIST sector taxonomy. Newly added funds do not inherit proper tax exemptions or trailing stop-loss guardrails.

4. **Single-Dimensional Parameter Optimization vs. Institutional Portfolio Optimization:**
   * [`StrategyOptimizer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py) only optimizes technical indicator thresholds (RSI, ATR) across a static basket of assets.
   * It lacks support for **Universe Screening** (e.g., selecting the Top $K$ momentum/Sharpe funds each month), **Asset Rotation**, and **Mathematical Portfolio Weight Optimization** (*Hierarchical Risk Parity / HRP*, *Risk Parity*, *Mean-Variance*).

5. **In-Memory Hardcoded Corporate Actions:**
   * Stock and fund share splits (e.g., `KNOWN_FUND_SPLITS` in [`data_loader.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/data_loader.py)) reside in an in-memory dictionary rather than a persistent database table.

---

## 2. Goals and Non-Goals

### Goals
* **G1 (Standardized Universe Baskets API & UI):** Provide institutional-grade universe presets (*BIST-30*, *BIST-100*, *BIST-Banka*, *TEFAS Hisse Yoğun*, *TEFAS Değişken*, *TEFAS Para Piyasası*, *TEFAS Borçlanma*, *Kıymetli Madenler*, *Karma/Dengeli*) accessible via `GET /api/market/universes` and 1-click selectable in the frontend dashboard.
* **G2 (Metadata-Driven Taxonomy & Risk Guardrails):** Refactor `TaxonomyRegistry` and `RiskManager` to determine asset types, tax rates, valör settlement schedules, and trailing stop-loss rules dynamically from TEFAS umbrella categories and BIST metadata, removing all hardcoded ticker string sets.
* **G3 (Dynamic Universe Screening & Periodic Rotation):** Implement a `UniverseScreener` within `BacktestEngine` capable of filtering and ranking assets (e.g., monthly top 5 TEFAS funds by rolling 90-day Sharpe / momentum) and rebalancing the portfolio dynamically across the backtest timeline.
* **G4 (Two-Tier Optimization Engine):** Expand `StrategyOptimizer` to support:
  1. *Indicator Parameter Optimization* across asset-class specific bounds.
  2. *Portfolio Weight Optimization* (Hierarchical Risk Parity (HRP), Inverse Volatility Risk Parity, Mean-Variance).
* **G5 (Persistent Corporate Actions & Split Registry):** Migrate `KNOWN_FUND_SPLITS` to an SQLite persistence table (`corporate_actions`) with automatic step-function split detection and manual override capability.

### Non-Goals
* Real-time tick-by-tick universe streaming (Medici operates on daily EOD bars and TEFAS valuation cycles).
* High-frequency intraday arbitrage between BIST spot and VIOP futures.
* Automated broker execution of complex basket orders (execution remains simulated or tracked in portfolio ledger).

---

## 3. User Stories / Use Cases

| ID | Persona | Story | Value |
| :--- | :--- | :--- | :--- |
| **US-1** | Quantitative Investor | As an investor, I want to select "BIST-30" or "TEFAS Hisse Yoğun Liderleri" with a single click in the backtest dashboard so that I do not have to manually research and type individual ticker symbols. | Eliminates manual friction, prevents user typo errors, and enables instant institutional basket backtesting. |
| **US-2** | Portfolio Manager | As a portfolio manager, I want the backtest engine to rank funds every month and rotate into the top 5 highest-momentum funds so that my strategy models real-world active rotation without survivorship bias. | Prevents survivorship bias and reflects realistic multi-year asset rotation alpha. |
| **US-3** | Risk Analyst | As a risk analyst, I want any newly listed TEFAS variable fund to automatically inherit the 3.5% trailing stop-loss guardrail based on its fund classification without having to hardcode its symbol in code. | Eliminates silent risk management bypasses for newly tracked funds. |
| **US-4** | Quantitative Researcher | As a researcher, I want to optimize portfolio weights using Hierarchical Risk Parity (HRP) alongside RSI/ATR indicator thresholds so that capital is allocated efficiently according to asset correlation and volatility. | Delivers higher Sharpe ratios and lower maximum drawdowns compared to static equal-weighting. |
| **US-5** | System Administrator | As an admin, I want corporate actions (splits, reverse splits) to be stored in the database so that historical price adjustments and portfolio lot scaling happen seamlessly without code deployments. | Ensures zero-downtime maintenance and accurate FIFO ledger state across corporate events. |

---

## 4. Technical Architecture & Component Specifications

```mermaid
graph TD
    subgraph UI ["Frontend (React / Vite)"]
        UI_Basket[Universe Selector / Presets Chips]
        UI_Form[Backtest & Optimize Form]
        UI_Opt[Two-Tier Optimizer Controls]
    end

    subgraph API ["FastAPI Routing Layer"]
        R_Univ["GET /api/market/universes"]
        R_BT["POST /api/backtest/run"]
        R_Opt["POST /api/backtest/optimize"]
    end

    subgraph CoreEngine ["Backtest & Signal Engine"]
        UScr[Universe Screener & Ranker]
        TaxReg[Metadata-Driven TaxonomyRegistry]
        BTEng[BacktestEngine with Dynamic Universe]
        StratOpt[Strategy & Weight Optimizer]
        RiskMgr[Adaptive RiskManager]
    end

    subgraph DataPersistence ["Data & Persistence Layer"]
        CADB[(SQLite: corporate_actions)]
        HistLoad[HistoricalDataLoader]
        TEFASAdp[TEFASAdapter / Bulk Metadata]
        BISTAdp[BISTAdapter / Sector Index Data]
    end

    UI_Basket --> R_Univ
    UI_Form --> R_BT
    UI_Opt --> R_Opt
    R_Univ --> TEFASAdp
    R_Univ --> BISTAdp
    R_BT --> BTEng
    R_Opt --> StratOpt
    BTEng --> UScr
    BTEng --> TaxReg
    BTEng --> RiskMgr
    BTEng --> HistLoad
    HistLoad --> CADB
```

---

### 4.1. Standardized Universe Baskets & API Contract

A new endpoint `GET /api/market/universes` will expose pre-curated and dynamic universe baskets:

```json
[
  {
    "id": "bist_30",
    "name": "BİST 30 Endeksi",
    "category": "EQUITY",
    "description": "Borsa İstanbul'un piyasa değeri ve likiditesi en yüksek 30 payı.",
    "asset_count": 30,
    "assets": ["AKBNK", "ARCLK", "ASELS", "BIMAS", "EREGL", "FROTO", "GARAN", "KCHOL", "KOZAL", "KRDMD", "PETKM", "PGSUS", "SAHOL", "SISE", "TCELL", "THYAO", "TOASO", "TUPRS", "YKBNK"]
  },
  {
    "id": "tefas_equity_leaders",
    "name": "TEFAS Hisse Senedi Yoğun Liderleri",
    "category": "TEFAS_FUND",
    "description": "0% Stopaj avantajlı, BIST hisse yoğun lider yatırım fonları.",
    "asset_count": 8,
    "assets": ["MAC", "TIE", "TTE", "YAS", "HKH", "IIH", "GMR", "ST1"]
  },
  {
    "id": "tefas_variable",
    "name": "TEFAS Değişken / Serbest Fonlar",
    "category": "TEFAS_FUND",
    "description": "Aktif yönetilen, çoklu varlık değişken fon sepeti.",
    "asset_count": 6,
    "assets": ["TCD", "TI3", "IPB", "NRC", "EID", "ZPE"]
  },
  {
    "id": "defensive_macro",
    "name": "Defansif & Makro Koruma Sepeti",
    "category": "MIXED",
    "description": "Altın, Eurobond, Para Piyasası ve Döviz koruma sepeti.",
    "asset_count": 5,
    "assets": ["GLD", "USD", "EUR", "TIV", "IPV"]
  }
]
```

### 4.2. Metadata-Driven Taxonomy Resolution

Refactor [`TaxonomyRegistry`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/taxonomy.py) to replace hardcoded ticker lists with dynamic metadata rules:

1. **TEFAS Umbrella Type Inspection:**
   * `Hisse Senedi Şemsiye Fonu` $\rightarrow$ `AssetType.EQUITY`, `valor_buy=1`, `valor_sell=2`, `stopaj=0.00%` (per Geçici 67. Madde).
   * `Değişken Şemsiye Fonu` $\rightarrow$ `AssetType.TEFAS_FUND`, `valor_buy=1`, `valor_sell=2..3`, `stopaj=10.00%`, trailing stop eligible.
   * `Para Piyasası Şemsiye Fonu` $\rightarrow$ `AssetType.MONEY_MARKET`, `valor_buy=0`, `valor_sell=0`, `stopaj=10.00%`.
   * `Borçlanma Araçları / Eurobond` $\rightarrow$ `AssetType.FIXED_INCOME`, `valor_buy=1`, `valor_sell=1..3`, `stopaj=10.00%`.
   * `Kıymetli Madenler Şemsiye Fonu` $\rightarrow$ `AssetType.GOLD`, `valor_buy=1`, `valor_sell=1..2`, `stopaj=10.00%`.

2. **Adaptive Risk Guardrail Evaluation:**
   * [`RiskManager.evaluate_exit_guardrails`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/risk_manager.py) determines trailing stop applicability via `taxonomy.is_high_beta_variable` rather than checking hardcoded string tuples `("TI3", "TCD", "IPB", "TTE")`.

### 4.3. Universe Screener & Dynamic Rotation Pipeline

In `src/backtest/engine.py` and `src/backtest/universe_screener.py`:

```python
class UniverseScreener:
    """Dynamically screens and ranks eligible assets at specified rebalancing frequencies."""
    
    def screen_universe(
        self,
        as_of_date: date,
        candidate_pool: list[str],
        metric: str = "momentum_90d", # 'sharpe_90d', 'volatility_inverse', 'return_30d'
        top_k: int = 5,
        min_history_days: int = 60
    ) -> list[str]:
        ...
```

* At the beginning of each rebalance period (e.g. monthly), `BacktestEngine` queries `UniverseScreener`.
* Assets exiting the Top $K$ trigger orderly liquidations; new entrants trigger allocation buy orders.

### 4.4. Two-Tier Optimization Engine

`StrategyOptimizer` in `src/backtest/optimizer.py` is extended to support two complementary optimization modes:

1. **Alpha Parameter Grid/Bayesian Search:**
   * Tunes signal rule parameters (`rsi_oversold`, `dip_buy_atr_multiplier`, `profit_take_atr_multiplier`) per asset-class taxonomy.
2. **Portfolio Weight Allocation Optimizer:**
   * **Hierarchical Risk Parity (HRP):** Computes tree-clustering covariance matrix of candidates to allocate inverse-variance risk weights without matrix inversion instability.
   * **Inverse Volatility Risk Parity:** Weights assets proportionally to $1 / \sigma_i$.
   * **Tax-Aware Expected Return / Minimum Volatility:** penalizes taxable funds by expected stopaj drag.

### 4.5. Corporate Actions Repository & Schema

New SQLite table `corporate_actions` managed via `CorporateActionRepository` in `src/persistence/`:

```sql
CREATE TABLE IF NOT EXISTS corporate_actions (
    id TEXT PRIMARY KEY,
    asset_code TEXT NOT NULL,
    action_type TEXT NOT NULL, -- 'SPLIT', 'BONUS_ISSUE', 'DIVIDEND'
    effective_date TEXT NOT NULL,
    factor REAL NOT NULL, -- e.g. 10000.0 for 10,000:1 split
    cash_amount REAL DEFAULT 0.0,
    source TEXT DEFAULT 'AUTO_DETECT', -- 'AUTO_DETECT', 'KAP', 'MANUAL'
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_corp_actions_asset_date ON corporate_actions(asset_code, effective_date);
```

---

## 5. Acceptance Criteria

| Criteria ID | Requirement | Verification Method |
| :--- | :--- | :--- |
| **AC-1** | `GET /api/market/universes` returns at least 6 distinct pre-configured universe baskets with asset counts and tickers. | Integration test in `tests/integration/test_market_universes_api.py`. |
| **AC-2** | Selecting a universe preset chip in `BacktestForm.jsx` populates the multi-select input with all basket constituent tickers in one action. | Frontend test in `src/dashboard-client/src/components/backtest/__tests__/BacktestForm.test.jsx`. |
| **AC-3** | `TaxonomyRegistry` correctly classifies any arbitrary TEFAS fund into its proper `AssetType`, valör schedule, and stopaj rate using TEFAS metadata, without ticker string hardcoding. | Unit test in `tests/unit/test_dynamic_taxonomy.py`. |
| **AC-4** | `RiskManager` triggers trailing stop-loss on all `AssetType.TEFAS_FUND` variable funds experiencing $>3.5\%$ drawdown from peak, without requiring the symbol to exist in a hardcoded tuple. | Unit test in `tests/unit/test_risk_guardrails_dynamic.py`. |
| **AC-5** | `UniverseScreener` successfully executes monthly Top-5 momentum rotation across a 20-fund pool without look-ahead bias or survivorship violations. | Backtest simulation test in `tests/unit/test_universe_screener.py`. |
| **AC-6** | `StrategyOptimizer` executes Hierarchical Risk Parity (HRP) weight allocation and outputs optimal asset weights alongside indicator parameters. | Optimizer test in `tests/unit/test_portfolio_weight_optimizer.py`. |
| **AC-7** | `CorporateActionRepository` records and retrieves share splits; `HistoricalDataLoader` reads splits from DB rather than hardcoded `KNOWN_FUND_SPLITS`. | Unit test in `tests/unit/test_corporate_actions_db.py`. |

---

## 6. Technical Constraints & Medici Stack Compliance

* **Language & Runtime:** Python 3.11+, strict typing with `mypy` / `pyright` compliance.
* **Backend:** FastAPI with dependency injection for `MarketService`, `TaxonomyRegistry`, and `CorporateActionRepository`.
* **Frontend:** React 18 / Vite with Tailwind CSS, `react-hook-form`, `zod`, and `lucide-react` icons.
* **Financial Calculations:** All monetary figures, portfolio balances, and share counts MUST strictly use `decimal.Decimal` with explicit quantization (zero floating point round-off in ledger accounting).
* **Deterministic Randomness:** All stochastic optimization (Monte Carlo, Random Search, Bootstrap) MUST accept a `random_seed` for test reproducibility.

---

## 7. Dependencies & Impacted Modules

| Module | Files Impacted | Nature of Change |
| :--- | :--- | :--- |
| `src/core/` | [`taxonomy.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/taxonomy.py), [`config.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/config.py), [`models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/models.py) | Dynamic classification, universe data models. |
| `src/market/` | [`service.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/service.py), [`tefas_adapter.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/adapters/tefas_adapter.py), [`bist_adapter.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/adapters/bist_adapter.py) | Universe basket provider, TEFAS metadata extraction. |
| `src/backtest/` | [`data_loader.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/data_loader.py), [`engine.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/engine.py), [`optimizer.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py), [`models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py), `universe_screener.py` | Screener, DB split loader, HRP optimization. |
| `src/portfolio/` | [`risk_manager.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/risk_manager.py), [`allocator.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/allocator.py) | Dynamic trailing stop logic, HRP weight allocation. |
| `src/persistence/` | `corporate_action_repository.py`, [`sqlite_adapter.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/persistence/adapters/sqlite_adapter.py) | SQLite table and repository for corporate actions. |
| `src/dashboard/` | `routes/market.py`, [`routes/backtest.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard/routes/backtest.py) | New universe routes, request validation. |
| `src/dashboard-client/`| [`BacktestForm.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.jsx), `Backtest.jsx` | Quick universe preset chips, optimizer mode toggle. |

---

## 8. Security & Data Protection Considerations

* **Input Sanitization & Injection Defense:** All universe search parameters, ticker symbols, and preset IDs must be validated against a strict alphanumeric whitelist regex (`^[A-Z0-9_\-\.]{1,12}$`).
* **Denial of Service (DoS) Protection:** Dynamic universe backtesting across large pools (e.g. BIST-100) must enforce an execution timeout (e.g. 60 seconds) and concurrency throttling in `src/worker.py` / `src/services/backtest.py`.
* **Zero External Data Leakage:** Market data fetching uses local SQLite caching (`historical_prices.db`) to minimize upstream API calls and prevent third-party profiling of backtest queries.

---

## 9. Performance & Scalability Requirements

* **Universe Lookup Latency:** `GET /api/market/universes` response time must be $< 20\text{ ms}$ (cached in memory).
* **Multi-Asset Warmup Preload:** Loading historical data for a 30-asset basket over 3 years must complete in $< 1.5\text{ seconds}$ when warm in SQLite cache.
* **HRP Optimization Speed:** Hierarchical Risk Parity computation for up to 50 assets must execute in $< 150\text{ ms}$ using vectorized NumPy / SciPy operations.

---

## 10. Phased Implementation Roadmap

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: Standard Baskets, Preset API & Dynamic Taxonomy (Sprint 1)               │
│ - GET /api/market/universes endpoint with BIST-30, BIST-100, TEFAS categories     │
│ - Frontend Preset chips on BacktestForm.jsx                                       │
│ - Dynamic TEFAS/BIST taxonomy classification (remove hardcoded ticker strings)    │
│ - Dynamic RiskManager trailing stop resolution                                    │
├───────────────────────────────────────────────────────────────────────────────────┤
│ PHASE 2: Corporate Actions DB & Data Loader Hardening (Sprint 2)                  │
│ - CorporateActionRepository and SQLite persistence                                │
│ - Migrate KNOWN_FUND_SPLITS to DB table                                           │
│ - Automated step-function split candidate detection                               │
├───────────────────────────────────────────────────────────────────────────────────┤
│ PHASE 3: Dynamic Universe Screening & Monthly Rotation (Sprint 3)                 │
│ - UniverseScreener with Rolling Sharpe & Momentum ranking                         │
│ - Dynamic universe rebalancing loop in BacktestEngine                             │
│ - Look-ahead bias prevention guards for screening dates                           │
├───────────────────────────────────────────────────────────────────────────────────┤
│ PHASE 4: Two-Tier Portfolio Optimization Engine (Sprint 4)                        │
│ - Hierarchical Risk Parity (HRP) & Inverse Volatility weight optimizers           │
│ - Multi-asset parameter tuning in StrategyOptimizer                               │
│ - Frontend visualization for optimal asset weight distribution                    │
└───────────────────────────────────────────────────────────────────────────────────┘
```

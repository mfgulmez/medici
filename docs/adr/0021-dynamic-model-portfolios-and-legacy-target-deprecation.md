# ADR 0021: Dynamic Model Portfolios and Legacy Target Deprecation

**Status:** Accepted  
**Date:** 2026-09-04  
**Deciders:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Consulted:** ADR 0012, ADR 0016, ADR 0017, ADR 0018, ADR 0019, ADR 0020, CFA Institute Asset Allocation Standards, BlackRock Aladdin SAA/TAA Framework  

---

## 1. Context

In early iterations of Medici, Strategic Asset Allocation (SAA) was modeled via a static configuration structure (`default_regime_targets` in `src/core/config.py`), which hardcoded specific fund tickers:
- `TIV` (30% Money Market)
- `TIE` (30% BIST 100 Dışı Equity Fund)
- `AFA` (20% Foreign Technology Fund)
- `GLD` (10% Gold Fund)

As the platform evolved to support **Dynamic Asset Taxonomies** (`AssetTaxonomy.BIST_EQUITY`, `TEFAS_VARIABLE`, `DEFENSIVE_MACRO`, etc.), **Bayesian Strategy Optimization**, **Hierarchical Risk Parity (HRP)**, and **Append-Only Model Registries**, this hardcoded structure created major operational issues:
1. **False Drift & Dashboard Clutter**: Portfolios holding custom equities or non-default TEFAS funds constantly received spurious rebalance alerts (e.g., `Weight 0.00% below min 20.00%` on `TIE`/`AFA`/`GLD`), confusing users.
2. **Coupling Violation**: The system hardcoded specific investment products in source code rather than allowing quantitative optimizer workflows or user-defined model portfolios to govern targets.
3. **Lack of Zero-State Invariance**: Newly created portfolios or pure alpha trading accounts were forced into a synthetic 4-fund allocation model rather than starting in a neutral state.

---

## 2. Decisions

In accordance with institutional portfolio management standards (CFA SAA/TAA, BlackRock Aladdin, SimCorp Dimension), we implement the following architectural changes:

### 2.1. Deprecation of Hardcoded `default_regime_targets`
- Completely deprecate `default_regime_targets` and hardcoded ticker constants in `src/core/config.py`.
- `PortfolioConfig.regime_targets` defaults to an empty dictionary `{}`.
- If no active Model Portfolio is bound to the portfolio, `Rebalancer.generate_rebalance_orders()` returns an empty list `[]`, guaranteeing **Zero-State Drift Invariance** (zero synthetic signals on unconfigured portfolios).

### 2.2. Relational Model Portfolio Registry (`model_portfolios`)
- Introduce a dedicated SQLite table and domain entity `ModelPortfolio`:
  ```sql
  CREATE TABLE IF NOT EXISTS model_portfolios (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL,
      source_study_id TEXT,
      taxonomy_bounds TEXT NOT NULL, -- JSON {AssetTaxonomy: {min: float, max: float}}
      asset_weights TEXT NOT NULL,   -- JSON {asset_code: {target: float, min: float, max: float, asset_type: str}}
      rebalance_drift_threshold REAL NOT NULL DEFAULT 0.05,
      is_active INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
  );
  ```
- **1-Click Promotion**: The **Portfolio Weight Optimizer** (`StrategyOptimizer` using HRP / Capped HRP / Core-Satellite) can save optimized weight vectors directly into `model_portfolios` and activate them as the live policy benchmark.

### 2.3. Macro Taxonomy Risk Budgeting
- Outer asset class boundaries ($W_{\min}, W_{\max}$) are managed at the `AssetTaxonomy` cluster level rather than individual tickers.
- Active strategy profiles for each taxonomy operate bottom-up selection within the allocated taxonomy risk budget.

### 2.4. Core-Satellite Capital Phasing & $T+0$ Cash Sweeps
- When a Model Portfolio specifies a Core-Satellite split (e.g. 65% Core, 35% Tactical):
  - **Core Capital**: Rebalanced into baseline model assets upon manual or auto-rebalance approval.
  - **Satellite Capital**: Held as cash reserve, deployed exclusively on validated alpha signals.
  - **Yield Sweep**: Unallocated cash $> 1,000\text{ TL}$ not earmarked for pending settlements is swept into $T+0$ Money Market Funds (PPF) in high-rate regimes to prevent inflation drag.

---

## 3. Consequences

### Positive
- **Zero False Rebalance Noise**: The Active Signals dashboard displays only genuine, high-conviction alpha signals from live models and explicit user-configured rebalance orders.
- **Institutional End-to-End Flow**: Direct 1-click bridge from Backtest/Optimization $\to$ Model Portfolio $\to$ Live Rebalancer & Tactical Blender.
- **Architectural Cleanliness**: Zero product/ticker hardcoding in core configuration files.

### Negative / Trade-offs
- Users who desire automated target rebalancing must explicitly save or activate a Model Portfolio (or HRP preset), rather than relying on unconfigured defaults.

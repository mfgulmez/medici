# ADR 0012: Dynamic Universe Selection, Metadata-Driven Taxonomy, and Hierarchical Risk Parity (HRP) Portfolio Optimization

**Status**: Accepted  
**Date**: 2026-08-20  
**Context**: Architectural stress-testing and institutional hardening of the multi-asset universe selection, taxonomy resolution, and portfolio optimization engine.  
**Related PRD**: [PRD-2026-003](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/dynamic-universe-and-asset-optimization-prd.md)  
**Related Spec**: [dynamic-universe-and-asset-optimization-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/dynamic-universe-and-asset-optimization-spec.md)  

---

## 1. Context

Inspection of Medici's backtesting and optimization engine identified critical coupling to static, hardcoded ticker symbols (`MAC`, `TCD`, `BENCHMARK_FUNDS`, `_asset_overrides`, `("TI3", "TCD", "IPB", "TTE")`). This introduced survivorship bias, prevented 1-click execution over standard market baskets (*BIST-30*, *TEFAS Hisse Yoğun*, *TEFAS Değişken*), and limited optimization strictly to indicator thresholds rather than mathematical portfolio weight allocation.

A Socratic interview evaluated quantitative finance industry standards to resolve key edge cases around transaction friction, multi-asset valör synchronization, numerical matrix stability, and corporate action idempotency.

---

## 2. Architectural Decisions

### D1: Standardized Market Universes & Preset API
* **Decision**: Implement `MarketUniverseProvider` in `src/market/universes.py` exposing curated baskets (`bist_30`, `tefas_equity_leaders`, `tefas_variable`, `defensive_macro`, `tefas_money_market`, `precious_metals`) via `GET /api/market/universes`.
* **Rationale**: Eliminates manual user typing, provides instant institutional basket backtesting, and enables one-click preset chips in `BacktestForm.jsx`.

### D2: Hysteresis Buffer & Minimum History Guard in Universe Screener
* **Decision**: 
  1. **Hysteresis Banding**: In periodic Top-$K$ ranking (e.g. $K=5$), apply a buffer $B=2$. Newly entering assets must rank in the Top 5 to be bought, while existing held assets are retained unless they drop to rank 8 or lower ($K+B$).
  2. **Minimum History Guard**: Assets with fewer than 60 trading days ($\sim 3$ months) of continuous historical data are excluded from statistical screener rankings.
* **Rationale**: Conforms to MSCI/S&P index methodology, eliminating turnover churning, valör transaction friction, and statistical variance noise from recent IPOs.

### D3: Valör-Synchronized Order Queue & Cash Earmarking
* **Decision**: When rotation occurs on date $T_0$, exit sales execute first; available settled cash ($T+0$) immediately funds initial buy orders. Forward settlement receivables (*pending cash*) are earmarked for designated buy orders and execute at the prevailing forward NAV on their exact clearing date $T_0 + N$.
* **Rationale**: Prevents unrealistic synthetic margin borrowing while modeling true institutional clearing friction in Turkish multi-asset markets ($T+1$ to $T+3$).

### D4: Dynamic Metadata-Driven Taxonomy & Risk Guardrails
* **Decision**: Refactor `TaxonomyRegistry` to inspect TEFAS umbrella fund type string patterns (*Hisse Senedi, Değişken, Serbest, Para Piyasası, Borçlanma, Kıymetli Madenler*) to dynamically determine asset class, tax rate (0% vs 10% Stopaj), and trailing stop-loss eligibility (`is_high_beta_variable`). Remove hardcoded ticker string sets in `TaxonomyRegistry` and `RiskManager`.
* **Rationale**: Ensures newly added or unlisted funds immediately inherit correct tax exemptions and trailing stop-loss guardrails without code changes.

### D5: Hierarchical Risk Parity (HRP) with Ledoit-Wolf Shrinkage & SPK Capping
* **Decision**: Implement Marcos López de Prado's HRP algorithm (Tree Clustering $\rightarrow$ Quasi-Diagonalization $\rightarrow$ Recursive Bisection) regularized by Ledoit-Wolf covariance shrinkage and a diagonal floor ($\epsilon = 10^{-7}$). Enforce an SPK-compliant single-asset weight ceiling ($W_{\max} = 25\%$) using iterative proportional redistribution (Capped HRP).
* **Rationale**: Eliminates matrix inversion instability in Markowitz mean-variance optimization while complying with institutional single-asset concentration limits.

### D6: SQLite Corporate Actions Persistence & Step-Function Verification
* **Decision**: Migrate `KNOWN_FUND_SPLITS` to an SQLite table `corporate_actions` with a `UNIQUE(asset_code, effective_date, action_type)` constraint. Auto-detected splits must satisfy round factor ratios ($F \in [2, 5, 10, 100, 1000, 10000] \pm 2.5\%$) and demonstrate $T+1$ persistence to disambiguate from market circuit breakers.
* **Rationale**: Guarantees database idempotency, zero-downtime split updates, and eliminates false-positive split triggers during flash crashes.

---

## 3. Consequences

### Positive
* **Survivorship-Bias Elimination**: Periodic universe screening and rotation allow realistic multi-year backtesting.
* **Friction-Controlled Turnover**: Hysteresis buffer prevents excessive commission/stopaj drag.
* **Institutional Risk & Weight Allocation**: HRP produces robust, diversified risk parity allocations superior to static equal-weighting.
* **Zero Hardcoded Tickers**: Taxonomy and risk guardrails automatically support the entire universe of $>500$ TEFAS funds and BIST equities.

### Negative / Trade-Offs
* **Computational Cost**: Rolling HRP covariance and tree clustering across 50 assets add $\sim 50\text{--}100\text{ ms}$ per rebalance date.
* **Asynchronous Execution Lag**: Valör-synchronized order queue delays full portfolio re-allocation by up to 3 business days for $T+3$ foreign/variable funds.

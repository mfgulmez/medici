# Engineering Specification: Taxonomy-Adaptive Strategy Presets, Execution Parity, and Institutional Risk Governance

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Related ADRs:**
- [ADR 0003: Optimizer Persistence & Parameter Provenance](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0003-optimizer-persistence-and-parameter-provenance.md)
- [ADR 0004: Backtest System Hardening & Industry Standards](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md)
- [ADR 0012: Dynamic Universe Selection and Portfolio Weight Optimization](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0012-dynamic-universe-selection-and-portfolio-weight-optimization.md)
- [ADR 0014: Trend-Gated Alpha and Convex Payoff Scaling](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0014-trend-gated-alpha-and-convex-payoff-scaling.md)  
**Related Specs:**
- [deflated-sharpe-plateau-scoring-and-parameter-pinning-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/deflated-sharpe-plateau-scoring-and-parameter-pinning-spec.md)
- [dynamic-universe-and-asset-optimization-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/dynamic-universe-and-asset-optimization-spec.md)
- [dynamic-tcmb-rate-and-real-return-optimizer-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/dynamic-tcmb-rate-and-real-return-optimizer-spec.md)  
**Date:** 2026-09-02  

---

## 1. Technical Problem Statement

Recent 3-year Bayesian optimization sweeps over all standard Varlık Havuzu universes (`bist_30`, `tefas_equity_leaders`, `tefas_variable`, `defensive_macro`, `tefas_money_market`, `precious_metals`) demonstrated high plateau breadths ($0.895 - 1.000$) and low cliff risk ($0.01 - 0.13$). However, translating these research findings into institutional production systems reveals five structural gaps across Medici's architecture:

1. **Static Global Presets vs. Asset Taxonomy Microstructure:**
   - Single-stock equities (`BİST 30`), mutual funds (`TEFAS Hisse / Değişken`), macro hedge instruments (`GLD`, `USD`, `EUR`), and money market instruments (`PPF`, `TIV`) have fundamentally different volatility, liquidity, settlement cycles, and price continuity.
   - Using a single static parameter preset across all asset types either over-restricts liquid equities or exposes illiquid funds to excessive churn.

2. **Execution Microstructure Disconnect (İleri Fiyatlama & Valör Lags):**
   - TEFAS mutual funds execute via forward pricing (*ileri fiyatlama*) at the next published NAV cycle ($T+1$) and require $T+1$ to $T+3$ value dates for redemption cash settlement.
   - Assuming instant intraday or same-bar fills on mutual funds creates unrealistic alpha expectations and fails to model overnight gap risk (*stop-loss gap slippage*).

3. **Macro Hurdle & Cash Drag Distortion in High-Inflation Regimes:**
   - In a macro environment with a 45–50% TCMB policy rate and 40–60% CPI inflation, assessing strategies purely on nominal trade P&L without dynamic overnight cash sweep creates a false optimization landscape. Uninvested cash must accrue dynamic repo yield, and performance must be deflated via CPI (*TÜFE*) to establish true real purchasing power growth.

4. **Multiple Hypothesis Testing & Production Gating:**
   - Optimizers testing hundreds of parameter variations risk selecting false discoveries. Production deployment must be strictly gated by a 4-Stage statistical verification criteria (Deflated Sharpe Ratio $p < 0.05$, Walk-Forward Efficiency $\ge 0.50$, Plateau Breadth $\ge 0.70$, Cliff Risk $\le 0.20$).

5. **Cross-Universe Allocation & Portfolio-Level Circuit Breakers:**
   - While individual universes were optimized independently, capital allocation across universes requires a formal **Core-Satellite** framework utilizing **Capped Hierarchical Risk Parity (HRP)** ($\le 25\%$ single-asset SPK limit) and an institutional **Portfolio-Level Drawdown Circuit Breaker** ($-5\%$ trailing drawdown triggers cash protection sweep).

---

## 2. Proposed Architecture Changes

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                 MEDICI INSTITUTIONAL QUANT ARCHITECTURE                                │
├──────────────────────────────────┬─────────────────────────────────────────────────────────────────────┤
│ src/market/universes.py          │ + Taxonomy-aware preset definitions (EQUITY, MULTI_ASSET, DEFENSIVE)│
│                                  │ + Taxonomy-calibrated optimal parameter profiles                    │
├──────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ src/core/models.py               │ + TaxonomyPresetProfile, ProductionGateReport, CircuitBreakerState  │
│                                  │ + AssetTaxonomy enum (BIST_EQUITY, TEFAS_FUND, MIXED, COMMODITY_FX) │
├──────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ src/backtest/simulator.py        │ In MockOEMS & BacktestEngine:                                       │
│                                  │ + Strict Forward NAV (İleri Fiyatlama) execution for TEFAS          │
│                                  │ + Valör-synchronized cash queue and stop-loss gap slippage          │
│                                  │ + Portfolio-level trailing drawdown circuit breaker (-5% threshold)│
├──────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ src/backtest/metrics.py          │ In PerformanceMetrics:                                              │
│                                  │ + GIPS cash overlay attribution (Pure Signal Alpha vs Repo Beta)    │
│                                  │ + Integrated 4-Gate Production Readiness score                      │
├──────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ src/portfolio/allocator.py       │ In PortfolioAllocator:                                              │
│                                  │ + Core-Satellite Allocation Engine (65% Macro-Core / 35% BIST-Sat)  │
│                                  │ + Capped Hierarchical Risk Parity (Capped HRP, SPK <=25% constraint)│
├──────────────────────────────────┼─────────────────────────────────────────────────────────────────────┤
│ src/dashboard-client/            │ In BacktestForm, BacktestDetail, and PortfolioView:                 │
│                                  │ + Taxonomy-adaptive 1-click preset selector                         │
│                                  │ + 4-Gate Production Readiness Badge (DSR, WFE, Plateau, Cliff)      │
│                                  │ + Portfolio Circuit Breaker status & Cash Sweep overlay             │
└──────────────────────────────────┴─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Mathematical Foundations & Implementation Formulations

### 3.1. Taxonomy-Calibrated Plateau Parameter Profiles

Based on empirical plateau optimization over 2023–2026 data, parameter manifolds are partitioned into 4 distinct institutional taxonomies:

```python
TAXONOMY_PRESETS = {
    "BIST_EQUITY": {
        "rsi_oversold": 20,
        "dip_buy_atr_multiplier": 2.42,
        "profit_take_atr_multiplier": 4.35,
        "profit_take_ratio": 0.80,
        "trailing_stop_atr_multiplier": 2.25,
        "sma_short": 90,
        "sma_long": 165,
        "cooldown_days": 3,
        "execution_model": "INTRADAY_BAR",
        "settlement_lag_days": 2,
    },
    "TEFAS_VARIABLE": {
        "rsi_oversold": 19,
        "dip_buy_atr_multiplier": 2.45,
        "profit_take_atr_multiplier": 4.55,
        "profit_take_ratio": 0.90,
        "trailing_stop_atr_multiplier": 2.40,
        "sma_short": 95,
        "sma_long": 160,
        "cooldown_days": 4,
        "execution_model": "FORWARD_NAV_T1",
        "settlement_lag_days": 2,
    },
    "DEFENSIVE_MACRO": {
        "rsi_oversold": 22,
        "dip_buy_atr_multiplier": 2.40,
        "profit_take_atr_multiplier": 4.60,
        "profit_take_ratio": 0.85,
        "trailing_stop_atr_multiplier": 2.20,
        "sma_short": 85,
        "sma_long": 165,
        "cooldown_days": 4,
        "execution_model": "FORWARD_NAV_T1",
        "settlement_lag_days": 1,
    },
    "COMMODITY_METALS": {
        "rsi_oversold": 21,
        "dip_buy_atr_multiplier": 2.42,
        "profit_take_atr_multiplier": 4.60,
        "profit_take_ratio": 0.85,
        "trailing_stop_atr_multiplier": 2.15,
        "sma_short": 90,
        "sma_long": 150,
        "cooldown_days": 4,
        "execution_model": "HYBRID_SETTLEMENT",
        "settlement_lag_days": 1,
    },
}
```

### 3.2. Forward NAV ($T+1$) Execution & Gap Slippage Model

For mutual funds under forward pricing:
1. Signal generated at bar $t$ (closing price $P_t$).
2. Order dispatched with execution timestamp $t+1$.
3. Fill occurs at $P_{t+1}$ (next official NAV).
4. If a stop-loss is triggered at threshold $P_{\text{stop}}$, the executed price is $P_{t+1}$, resulting in gap slippage:
\[
\text{Slippage}_{\text{gap}} = \max(0, P_{\text{stop}} - P_{t+1})
\]
5. Proceeds from sell orders are held in `pending_settlements` and are only released for reinvestment at $t + N_{\text{valör}}$.

### 3.3. Institutional 4-Gate Production Readiness Rule

A strategy preset is certified for live capital allocation if and only if all 4 gates pass:

\[
\text{Gate}_{\text{Production}} = \begin{cases} 
\text{PASS}, & \text{if } p_{\text{DSR}} < 0.05 \land \text{WFE} \ge 0.50 \land \text{Breadth}_{\text{Plateau}} \ge 0.70 \land \text{Risk}_{\text{Cliff}} \le 0.20 \land N_{\text{trades}} \ge 30 \\
\text{FAIL}, & \text{otherwise}
\end{cases}
\]

### 3.4. Portfolio-Level Drawdown Circuit Breaker

The execution engine monitors peak portfolio equity $E_{\max}(t)$. At any bar $t$:
\[
\text{Drawdown}_{\text{portfolio}}(t) = \frac{E_{\max}(t) - E(t)}{E_{\max}(t)}
\]
- If $\text{Drawdown}_{\text{portfolio}}(t) \ge 0.05$ ($-5\%$ trailing drawdown):
  1. Trigger immediate emergency liquidation of volatile equity/fund positions to $T+0$ Money Market (`PPF`/`TIV`) or cash.
  2. Transition strategy state to `CIRCUIT_BREAKER_ACTIVE`.
  3. Suppress all new buy signal evaluations for a mandatory lockout period ($T_{\text{lockout}} = 10\text{ trading days}$).

---

## 4. Interface Definitions

### 4.1. Core Data Models (`src/core/models.py`)

```python
from enum import Enum
from pydantic import BaseModel, Field
from typing import Any, Optional


class AssetTaxonomy(str, Enum):
    BIST_EQUITY = "BIST_EQUITY"
    TEFAS_VARIABLE = "TEFAS_VARIABLE"
    DEFENSIVE_MACRO = "DEFENSIVE_MACRO"
    TEFAS_MONEY_MARKET = "TEFAS_MONEY_MARKET"
    COMMODITY_METALS = "COMMODITY_METALS"


class TaxonomyPresetProfile(BaseModel):
    taxonomy: AssetTaxonomy
    name: str
    description: str
    rsi_oversold: int
    dip_buy_atr_multiplier: float
    profit_take_atr_multiplier: float
    profit_take_ratio: float
    trailing_stop_atr_multiplier: float
    sma_short: int
    sma_long: int
    cooldown_days: int
    execution_model: str
    settlement_lag_days: int


class ProductionGateReport(BaseModel):
    is_production_ready: bool
    dsr_p_value: float
    dsr_passed: bool
    wfe: Optional[float]
    wfe_passed: bool
    plateau_breadth: float
    plateau_passed: bool
    cliff_risk: float
    cliff_passed: bool
    trade_count: int
    trade_count_passed: bool
    rejection_reasons: list[str] = Field(default_factory=list)


class CircuitBreakerConfig(BaseModel):
    enabled: bool = True
    max_trailing_drawdown_pct: float = 5.0
    liquidation_target: str = "TIV"  # T+0 Money Market Fund
    lockout_days: int = 10
```

### 4.2. API Routes (`src/dashboard/routes/market.py` & `src/dashboard/routes/backtest.py`)

```python
@router.get("/market/taxonomy-presets", response_model=list[TaxonomyPresetProfile])
async def list_taxonomy_presets() -> list[TaxonomyPresetProfile]:
    """Returns industry-standard, plateau-calibrated strategy presets for all asset taxonomies."""
    from src.market.universes import MarketUniverseProvider

    return MarketUniverseProvider.get_taxonomy_presets()


@router.get("/backtest/production-gate/{study_id}", response_model=ProductionGateReport)
async def evaluate_production_gate(study_id: str) -> ProductionGateReport:
    """Evaluates the 4 institutional statistical gates on an optimization study."""
    from src.services.backtest import BacktestService

    return await BacktestService.evaluate_production_gate(study_id)
```

---

## 5. Test Seams & Acceptance Criteria

| Test ID | Level | Test File | Description | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- |
| **UT-TAX-01** | Unit | `tests/unit/test_market_universe_presets.py` | Verify taxonomy presets load exact calibrated parameters. | All 5 taxonomies present, parameters match spec within $\pm 0.001$. |
| **UT-OEMS-01**| Unit | `tests/unit/test_forward_nav_execution.py` | Verify TEFAS orders execute at $T+1$ NAV and honor valör cash settlement. | Order executed at $t+1$ bar price; cash locked until $t+N$. |
| **UT-BRK-01** | Unit | `tests/unit/test_portfolio_circuit_breaker.py` | Verify portfolio $-5\%$ drawdown triggers circuit breaker and lockout. | Positions liquidated, state set to `CIRCUIT_BREAKER_ACTIVE`, orders blocked for 10 days. |
| **IT-GATE-01**| Integration | `tests/integration/test_production_gate_api.py` | Verify 4-gate production validation endpoint. | Valid studies return passing report; overfit/low-breadth studies return structured rejections. |
| **IT-HRP-01** | Integration | `tests/integration/test_core_satellite_hrp.py` | Verify Capped HRP allocates $\le 25\%$ per asset across Core-Satellite baskets. | No single asset weight $> 0.25$, Core basket weight $\in [0.60, 0.70]$. |

---

## 6. Migration & Backward Compatibility Plan

1. **Database Schema:**
   - No breaking database schema migrations required.
   - `OptimizationResult` and `BacktestResult` schemas add optional fields with default fallbacks (`None`), ensuring existing JSON results in `data/optimizer_results/` remain fully compatible.
2. **Frontend Parity:**
   - The React `BacktestForm` will provide a dropdown to select presets by taxonomy (e.g. "BİST Hisse", "TEFAS Fon", "Defansif Makro") while retaining manual override inputs for custom exploration.

---

## 7. Dependency & Performance Impact Analysis

- **Compute Overhead:** Forward NAV execution and circuit breaker checks operate in-line during backtest bar iteration with $O(1)$ complexity, adding $< 2\text{ ms}$ per backtest run.
- **Dependencies:** Uses existing NumPy, SciPy, and Pydantic libraries; no new external Python dependencies introduced.
- **Code Coverage Target:** $\ge 75\%$ on all new files (`test_market_universe_presets.py`, `test_forward_nav_execution.py`, `test_portfolio_circuit_breaker.py`).

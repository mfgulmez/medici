# Engineering Specification: Dynamic Universe Selection, Standardized Baskets & Portfolio Optimization Engine

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Related PRD:** [PRD-2026-003: Dynamic Universe Selection, Standardized Baskets, and Portfolio Optimization Engine](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/dynamic-universe-and-asset-optimization-prd.md)  
**Related ADRs:** [ADR 0004](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md), [ADR 0008](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0008-corporate-action-execution-and-settlement-integrity.md), [ADR 0009](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0009-tefas-forward-pricing-and-stop-loss-gap-slippage.md), [ADR 0010](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0010-cash-overlay-attribution-and-dynamic-sweep-indexing.md)  
**Date:** 2026-08-20  

---

## 1. Technical Problem Statement

Medici's backtesting, signal generation, and optimization systems suffer from tight coupling to hardcoded asset symbols across multiple architecture layers:

1. **Static Invariant Asset Lists in Backtesting:**
   * In [`BacktestForm.jsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.jsx), `funds_to_trade` is seeded with `['MAC', 'TCD']`, and the dropdown contains 15 hardcoded options.
   * In [`src/backtest/models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py), `BENCHMARK_FUNDS` is hardcoded to 9 specific TEFAS funds (`IPB`, `TIE`, `TTE`, `AFA`, `YAY`, `AYA`, `IPV`, `GLD`, `TCA`).
   * No API route exists to fetch curated market universes (e.g., BIST-30, BIST-100, TEFAS Hisse Yoğun, TEFAS Değişken).

2. **Survivorship & Selection Bias:**
   * Strategies run on static sets of today's high-performing assets over historical horizons (2023–2026) introduce survivorship bias.
   * The backtest engine cannot re-screen and rotate into top-performing assets periodically (e.g., monthly rolling Sharpe or momentum ranking).

3. **Brittle String-Matching in Classification & Risk Guardrails:**
   * [`TaxonomyRegistry`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/taxonomy.py) uses static dictionaries (`_asset_overrides` and `get_fund_asset_type`) for 12 funds (`TIE`, `TTE`, `AYA`, `YAS`, `HKH`, `MAC`, `TIV`, `IPB`, `PPF`, `AFA`, `YAY`, `IPV`), defaulting all other 3-letter tickers to generic `TEFAS_FUND`.
   * [`RiskManager.evaluate_exit_guardrails`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/portfolio/risk_manager.py) performs literal string checks (`if asset_code in ("TI3", "TCD", "IPB", "TTE"):`) for trailing stop-losses.

4. **Single-Dimensional Strategy Optimizer:**
   * [`StrategyOptimizer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py) evaluates indicator thresholds (RSI, ATR) across the same static basket without supporting **Hierarchical Risk Parity (HRP)**, **Inverse Volatility Risk Parity**, or **Universe Screening**.

5. **In-Memory Corporate Actions Registry:**
   * [`HistoricalDataLoader`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/data_loader.py) reads fund splits from an in-memory dictionary (`KNOWN_FUND_SPLITS = {"TI3": [...]}`).

---

## 2. Proposed Architecture Changes

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              MEDICI ARCHITECTURE OVERVIEW                              │
├──────────────────────────────────┬─────────────────────────────────────────────────────┤
│ src/market/universes.py          │ UniverseProvider & Pre-Curated Baskets (BIST/TEFAS) │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/dashboard/routes/market.py   │ GET /api/market/universes (FastAPI Route)           │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/core/taxonomy.py             │ Dynamic Umbrella Metadata-Driven Taxonomy           │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/portfolio/risk_manager.py    │ Taxonomy-Driven Adaptive Stop-Loss (No Ticker Sets) │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/universe_screener.py│ Point-in-Time Screener & Monthly Asset Ranker       │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/optimizer.py        │ Hierarchical Risk Parity (HRP) & Weight Optimizer   │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/persistence/corporate_action_│ SQLite corporate_actions Table & Repository         │
│ repository.py                    │                                                     │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/dashboard-client/            │ Universe Preset Chips & Dynamic Basket Selector UI  │
└──────────────────────────────────┴─────────────────────────────────────────────────────┘
```

---

## 3. Interface Definitions & Data Models

### 3.1. Market Universe Provider & Route (`src/market/universes.py` & `src/dashboard/routes/market.py`)

#### Pydantic Model (`src/core/models.py`)
```python
from pydantic import BaseModel, Field


class MarketUniverseItem(BaseModel):
    id: str
    name: str
    category: str  # "BIST_EQUITY" | "TEFAS_FUND" | "COMMODITY_FX" | "MIXED"
    description: str
    asset_count: int
    assets: list[str]
    default_rebalance_frequency: str = "monthly"  # "none" | "monthly" | "quarterly"


class MarketUniverseResponse(BaseModel):
    universes: list[MarketUniverseItem]
```

#### Universe Provider Implementation (`src/market/universes.py`)
```python
import logging
from typing import Any
from src.core.models import MarketUniverseItem

logger = logging.getLogger(__name__)

STANDARD_UNIVERSES: list[dict[str, Any]] = [
    {
        "id": "bist_30",
        "name": "BİST 30 Endeksi",
        "category": "BIST_EQUITY",
        "description": "Borsa İstanbul'un piyasa değeri ve likiditesi en yüksek 30 payı.",
        "assets": [
            "AKBNK",
            "ARCLK",
            "ASELS",
            "BIMAS",
            "EREGL",
            "FROTO",
            "GARAN",
            "GUBRF",
            "HEKTS",
            "KCHOL",
            "KOZAL",
            "KRDMD",
            "OYAKC",
            "PETKM",
            "PGSUS",
            "SAHOL",
            "SASA",
            "SISE",
            "TCELL",
            "THYAO",
            "TOASO",
            "TUPRS",
            "YKBNK",
            "ASTOR",
            "ENKAI",
            "KONTR",
            "ALARK",
            "ISCTR",
            "ODAS",
            "EKGYO",
        ],
    },
    {
        "id": "tefas_equity_leaders",
        "name": "TEFAS Hisse Senedi Yoğun Liderleri",
        "category": "TEFAS_FUND",
        "description": "0% Stopaj avantajlı, BIST hisse senedi yoğun lider yatırım fonları.",
        "assets": ["MAC", "TIE", "TTE", "YAS", "HKH", "IIH", "GMR", "ST1"],
    },
    {
        "id": "tefas_variable",
        "name": "TEFAS Değişken / Serbest Fonlar",
        "category": "TEFAS_FUND",
        "description": "Aktif yönetilen, çoklu varlık değişken fon sepeti.",
        "assets": ["TCD", "TI3", "IPB", "NRC", "EID", "ZPE", "BUY", "SUA"],
    },
    {
        "id": "defensive_macro",
        "name": "Defansif & Makro Koruma Sepeti",
        "category": "MIXED",
        "description": "Altın, Eurobond, Para Piyasası ve Döviz koruma sepeti.",
        "assets": ["GLD", "USD", "EUR", "TIV", "IPV", "PPF"],
    },
    {
        "id": "tefas_money_market",
        "name": "TEFAS Para Piyasası (Nakit / Likit)",
        "category": "TEFAS_FUND",
        "description": "T+0 valörlü, günlük getiri sağlayan para piyasası fonları.",
        "assets": ["TIV", "PPF", "TI1", "801", "802", "803"],
    },
    {
        "id": "precious_metals",
        "name": "Kıymetli Madenler (Altın & Gümüş)",
        "category": "COMMODITY_FX",
        "description": "Fiziki ve borsa işlem gören kıymetli madenler ve fonlar.",
        "assets": ["GLD", "ALTINS1", "GGK", "KZL", "OTJ"],
    },
]


class MarketUniverseProvider:
    @classmethod
    def get_all_universes(cls) -> list[MarketUniverseItem]:
        results = []
        for u in STANDARD_UNIVERSES:
            results.append(
                MarketUniverseItem(
                    id=u["id"],
                    name=u["name"],
                    category=u["category"],
                    description=u["description"],
                    asset_count=len(u["assets"]),
                    assets=u["assets"],
                )
            )
        return results

    @classmethod
    def get_universe_by_id(cls, universe_id: str) -> MarketUniverseItem | None:
        for u in cls.get_all_universes():
            if u.id == universe_id:
                return u
        return None
```

#### FastAPI Route (`src/dashboard/routes/market.py`)
```python
@router.get("/market/universes", response_model=list[MarketUniverseItem])
async def list_market_universes() -> list[MarketUniverseItem]:
    """Retrieve pre-curated market universe baskets (BIST-30, TEFAS categories, Defensive)."""
    from src.market.universes import MarketUniverseProvider

    return MarketUniverseProvider.get_all_universes()
```

---

### 3.2. Metadata-Driven Taxonomy Normalization (`src/core/taxonomy.py`)

Refactor `TaxonomyRegistry` to eliminate rigid static sets:

```python
class AssetTaxonomy:
    asset_type: AssetType
    valor_buy_days: int
    valor_sell_days: int
    stopaj_rate: Decimal
    market_proxy: str | None = None
    tefas_cutoff_time: time | None = None
    industry_sector: str = "GENERAL"
    is_high_beta_variable: bool = False


class TaxonomyRegistry:
    # Umbrella fund category heuristics mapping
    _TEFAS_CATEGORY_MAP = {
        "HİSSE SENEDİ": (AssetType.EQUITY, 1, 2, Decimal("0.00"), "EQUITY", False),
        "DEĞİŞKEN": (AssetType.TEFAS_FUND, 1, 2, Decimal("0.10"), "VARIABLE", True),
        "SERBEST": (AssetType.TEFAS_FUND, 1, 2, Decimal("0.10"), "VARIABLE", True),
        "FON SEPETİ": (AssetType.TEFAS_FUND, 1, 3, Decimal("0.10"), "FUNDS", False),
        "BORÇLANMA": (
            AssetType.FIXED_INCOME,
            1,
            1,
            Decimal("0.10"),
            "FIXED_INCOME",
            False,
        ),
        "EUROBOND": (
            AssetType.FIXED_INCOME,
            1,
            3,
            Decimal("0.10"),
            "FOREIGN_FIXED",
            False,
        ),
        "PARA PİYASASI": (
            AssetType.MONEY_MARKET,
            0,
            0,
            Decimal("0.10"),
            "DEFENSIVE",
            False,
        ),
        "KIYMETLİ MADENLER": (
            AssetType.GOLD,
            1,
            1,
            Decimal("0.10"),
            "COMMODITY",
            False,
        ),
        "KATILIM": (AssetType.TEFAS_FUND, 1, 2, Decimal("0.00"), "ISLAMIC", False),
        "YABANCI": (
            AssetType.FOREIGN_EQUITY,
            1,
            3,
            Decimal("0.10"),
            "FOREIGN_EQUITY",
            False,
        ),
    }

    @classmethod
    def resolve_tefas_metadata(
        cls, fund_code: str, fund_title: str = "", fund_type: str = ""
    ) -> AssetTaxonomy:
        """Dynamically builds taxonomy from TEFAS fund title / type string."""
        upper_title = f"{fund_title} {fund_type}".upper()

        for key, (
            a_type,
            buy_v,
            sell_v,
            stopaj,
            sector,
            is_var,
        ) in cls._TEFAS_CATEGORY_MAP.items():
            if key in upper_title:
                return AssetTaxonomy(
                    asset_type=a_type,
                    valor_buy_days=buy_v,
                    valor_sell_days=sell_v,
                    stopaj_rate=stopaj,
                    tefas_cutoff_time=time(13, 30),
                    industry_sector=sector,
                    is_high_beta_variable=is_var,
                )

        # Fallback to standard TEFAS fund
        return AssetTaxonomy(
            asset_type=AssetType.TEFAS_FUND,
            valor_buy_days=1,
            valor_sell_days=2,
            stopaj_rate=Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="FUNDS",
            is_high_beta_variable=False,
        )
```

### 3.3. Dynamic Stop-Loss Guardrails in RiskManager (`src/portfolio/risk_manager.py`)

Replace `if asset_code in ("TI3", "TCD", "IPB", "TTE"):` with taxonomy-based resolution:

```python
def evaluate_exit_guardrails(
    self,
    asset_code: str,
    current_price: Decimal,
    entry_price: Decimal,
    peak_price: Decimal,
    atr: Decimal | None = None,
) -> StopLossCheckResult:
    if current_price <= Decimal("0"):
        return StopLossCheckResult(False, "NONE", Decimal("0"), 0.0)

    taxonomy = TaxonomyRegistry.get(asset_code)

    # 1. High-Beta / Variable TEFAS Funds: 3.5% Trailing Stop from Peak
    if getattr(
        taxonomy, "is_high_beta_variable", False
    ) or taxonomy.industry_sector in ("VARIABLE", "TECHNOLOGY"):
        if peak_price > Decimal("0") and current_price < peak_price:
            drawdown_from_peak = float((peak_price - current_price) / peak_price)
            if drawdown_from_peak >= 0.035:
                return StopLossCheckResult(
                    should_exit=True,
                    exit_type="TRAILING_STOP",
                    stop_price=peak_price * Decimal("0.965"),
                    current_loss_pct=drawdown_from_peak * 100,
                )

    # 2. BIST Spot Equities: Dynamic ATR or 5% Hard Stop
    if taxonomy.asset_type in (AssetType.EQUITY, AssetType.IPO):
        if entry_price > Decimal("0") and current_price < entry_price:
            loss_from_entry = float((entry_price - current_price) / entry_price)
            hard_limit = 0.05
            if atr and atr > Decimal("0"):
                atr_limit = float((Decimal("2.0") * atr) / entry_price)
                hard_limit = min(hard_limit, atr_limit)
            if loss_from_entry >= hard_limit:
                return StopLossCheckResult(
                    should_exit=True,
                    exit_type="HARD_STOP",
                    stop_price=entry_price * Decimal(str(1 - hard_limit)),
                    current_loss_pct=loss_from_entry * 100,
                )

    return StopLossCheckResult(False, "NONE", Decimal("0"), 0.0)
```

---

### 3.4. Universe Screener & Periodic Rotation (`src/backtest/universe_screener.py`)

```python
import numpy as np
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.backtest.data_loader import HistoricalDataLoader


class UniverseScreener:
    """
    Ranks and filters a candidate pool of assets at periodic rebalance dates.
    Guards strictly against look-ahead bias by only evaluating data up to as_of_date.
    """

    def __init__(self, data_loader: "HistoricalDataLoader") -> None:
        self.data_loader = data_loader

    def rank_assets(
        self,
        candidate_assets: list[str],
        as_of_date: date,
        lookback_days: int = 90,
        metric: str = "sharpe",  # "sharpe" | "momentum" | "inverse_vol"
        top_k: int = 5,
    ) -> list[str]:
        scores: list[tuple[str, float]] = []

        for asset in candidate_assets:
            prices = self.data_loader.get_historical_series(
                asset, end_date=as_of_date, lookback=lookback_days
            )
            if len(prices) < 20:
                continue

            arr = np.array([float(p) for p in prices if p > Decimal("0")])
            if len(arr) < 20:
                continue

            returns = np.diff(arr) / arr[:-1]
            if len(returns) == 0 or np.std(returns) == 0:
                continue

            if metric == "sharpe":
                score = float(np.mean(returns) / np.std(returns) * np.sqrt(252))
            elif metric == "momentum":
                score = float((arr[-1] - arr[0]) / arr[0])
            elif metric == "inverse_vol":
                score = float(1.0 / (np.std(returns) + 1e-6))
            else:
                score = float(np.mean(returns))

            scores.append((asset, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [asset for asset, _ in scores[:top_k]]
```

---

### 3.5. Hierarchical Risk Parity (HRP) Portfolio Optimizer (`src/backtest/optimizer.py`)

Implementation of Marcos López de Prado's Hierarchical Risk Parity algorithm for portfolio weight optimization:

```python
import numpy as np
import scipy.cluster.hierarchy as sch
from scipy.spatial.distance import squareform


def get_quasi_diag(link: np.ndarray) -> list[int]:
    """Sort clustered items by hierarchical tree distances."""
    link = link.astype(int)
    sort_ix = [link[-1, 0], link[-1, 1]]
    num_items = link[-1, 3]
    while max(sort_ix) >= num_items:
        sort_ix0 = sort_ix[:]
        sort_ix = []
        for i in sort_ix0:
            if i >= num_items:
                sort_ix.append(link[i - num_items, 0])
                sort_ix.append(link[i - num_items, 1])
            else:
                sort_ix.append(i)
    return sort_ix


def get_cluster_var(cov: np.ndarray, c_items: list[int]) -> float:
    """Compute cluster variance using inverse-variance weights."""
    sub_cov = cov[np.ix_(c_items, c_items)]
    iv = 1.0 / np.diag(sub_cov)
    w = (iv / np.sum(iv)).reshape(-1, 1)
    c_var = float(np.dot(np.dot(w.T, sub_cov), w)[0, 0])
    return c_var


def get_rec_bisection(cov: np.ndarray, sort_ix: list[int]) -> np.ndarray:
    """Recursive bisection allocation based on cluster variances."""
    w = np.ones((len(sort_ix), 1))
    c_items = [sort_ix]
    while len(c_items) > 0:
        c_items0 = c_items[:]
        c_items = []
        for i in range(len(c_items0)):
            item = c_items0[i]
            if len(item) > 1:
                mid = len(item) // 2
                left = item[:mid]
                right = item[mid:]
                c_items.append(left)
                c_items.append(right)
                var_left = get_cluster_var(cov, left)
                var_right = get_cluster_var(cov, right)
                alpha = 1.0 - var_left / (var_left + var_right)
                w[left] *= alpha
                w[right] *= 1.0 - alpha
    return w.flatten()


def compute_hrp_weights(returns_matrix: np.ndarray) -> np.ndarray:
    """
    Computes Hierarchical Risk Parity (HRP) asset weights given an (N_samples, N_assets) returns matrix.
    Eliminates inversion instability present in Markowitz Mean-Variance optimization.
    """
    corr = np.corrcoef(returns_matrix, rowvar=False)
    cov = np.cov(returns_matrix, rowvar=False)
    dist = np.sqrt((1.0 - corr) / 2.0)
    np.fill_diagonal(dist, 0.0)

    # 1. Tree Clustering
    link = sch.linkage(squareform(dist), method="single")

    # 2. Quasi-Diagonalization
    sort_ix = get_quasi_diag(link)

    # 3. Recursive Bisection
    weights = get_rec_bisection(cov, sort_ix)
    return weights / np.sum(weights)
```

---

### 3.6. SQLite Corporate Actions Repository (`src/persistence/corporate_action_repository.py`)

```python
import sqlite3
from datetime import date
from decimal import Decimal
from src.core.models import CorporateAction, CorporateActionType
from src.core.resilience import sqlite_retry


class CorporateActionRepository:
    def __init__(self, db_path: str = "data/medici.db") -> None:
        self.db_path = db_path
        self._init_db()

    @sqlite_retry()
    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS corporate_actions (
                    id TEXT PRIMARY KEY,
                    asset_code TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    effective_date TEXT NOT NULL,
                    factor TEXT NOT NULL,
                    cash_amount TEXT DEFAULT '0.0',
                    source TEXT DEFAULT 'AUTO_DETECT',
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_corp_actions_asset_date ON corporate_actions(asset_code, effective_date)"
            )
            conn.commit()

    @sqlite_retry()
    def get_actions_for_asset(self, asset_code: str) -> list[CorporateAction]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT asset_code, effective_date, action_type, factor FROM corporate_actions WHERE asset_code = ? ORDER BY effective_date ASC",
                (asset_code,),
            )
            rows = cur.fetchall()
            return [
                CorporateAction(
                    asset_code=r[0],
                    effective_date=date.fromisoformat(r[1]),
                    action_type=CorporateActionType(r[2]),
                    factor=Decimal(r[3]),
                )
                for r in rows
            ]
```

---

## 4. Frontend UI/UX Specifications (`src/dashboard-client/src/components/backtest/BacktestForm.jsx`)

1. **Universe Preset Chips:**
   * Render horizontal pills above the `funds_to_trade` selector:
     * `[🌟 BİST 30]` `[📈 TEFAS Hisse Liderleri]` `[⚡ TEFAS Değişken]` `[🛡️ Defansif Makro]` `[💰 Para Piyasası]`
   * Clicking a chip replaces or appends the constituent tickers into `funds_to_trade` and sets a corresponding badge.

2. **Optimization Mode Switcher:**
   * Add selector in optimization tab:
     * **Alpha Parameter Tuning** (Grid / Bayesian)
     * **Portfolio Weight Allocation** (Hierarchical Risk Parity, Inverse Volatility, Equal Weight)
     * **Combined Alpha + Allocation Search**

---

## 5. Test Seams & Verification Plan

| Test Suite | File Path | Test Scenario | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **API Contract** | `tests/integration/test_market_universes_api.py` | `GET /api/market/universes` returns valid JSON with 6 standard baskets. | Status 200, schema validation passes. |
| **Taxonomy Unit** | `tests/unit/test_dynamic_taxonomy.py` | Feed fund titles ("...Hisse Senedi Yoğun Fonu", "...Değişken Fon") to `TaxonomyRegistry`. | Returns 0% stopaj for Equity and trailing stop enabled for Variable. |
| **Risk Guardrail** | `tests/unit/test_risk_guardrails_dynamic.py` | Simulate 4% price drop on arbitrary unlisted variable fund. | Generates `TRAILING_STOP` without hardcoded symbol check. |
| **Universe Screener** | `tests/unit/test_universe_screener.py` | Rank 10 assets on 90-day momentum with zero future data. | Highest momentum assets selected in exact sorted order without look-ahead leakage. |
| **HRP Optimizer** | `tests/unit/test_hrp_optimizer.py` | Run HRP on synthetic correlated asset returns. | Weights sum to 1.0, lower-volatility and uncorrelated assets receive higher allocation. |
| **Corporate Actions DB** | `tests/unit/test_corporate_actions_db.py` | Store split event and load via `HistoricalDataLoader`. | Multiplier correctly adjusts price series and holding quantity. |

---

## 6. Migration & Deployment Plan

1. **Database Migration:**
   * Run idempotent schema initialization in `src/persistence/corporate_action_repository.py` to create the `corporate_actions` table.
   * Populate initial baseline entries (`TI3` split of 10,000:1 on `2025-01-20`).
2. **Backward Compatibility:**
   * Requests containing individual `funds_to_trade` arrays continue to execute without modification.
   * Existing saved backtest results and study artifacts remain valid.

---

## 7. Dependency & Quality Gate Analysis

* **Runtime:** Python 3.11, FastAPI, React 18, Vite.
* **Libraries:** `scipy` (Hierarchical tree clustering `scipy.cluster.hierarchy`), `numpy`, `httpx`, `pydantic`.
* **Quality Gates:**
  * Strict typing: Zero `mypy` / `pyright` errors.
  * Formatting: 100% `ruff` and `biome` compliant.
  * Coverage: Unit test coverage $> 70\%$ on new modules (`universe_screener.py`, `universes.py`, `corporate_action_repository.py`).

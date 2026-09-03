# Engineering Specification: Dynamic and Statistical Bad-Tick Filtering Protocol

## 1. Technical Problem Statement

Upstream data providers (TEFAS, BIST, TCMB, EVDS, Yahoo Finance) periodically emit corrupted price ticks into Medici. These anomalies manifest in several distinct modes:
1. **Multi-Market Component Synchronization Dropouts**: Foreign leg closed on US holidays while Turkish bank leg updates live, causing severe unit value collapses (e.g. Gram Gold collapsing 99.98% to $0.117$ TL).
2. **Feed Parsing Glitches & Misplaced Decimals**: Feed providers shifting decimal places (e.g. $10.50 \rightarrow 105.0$ or $0.05 \rightarrow 50.0$), inverted buy/sell spreads, or emitting literal zero / negative ticks.
3. **Unannounced Corporate Actions (Fund Splits)**: TEFAS funds dividing unit value (e.g., `TI3` 10,000:1 katılım payı bölünmesi) creating a single-day 99.99% nominal price step-down that pollutes indicator moving averages if not backward-adjusted.

Static hardcoded filters (e.g. `price < 500 TL` for gold) are fragile and scale poorly across hundreds of tickers. Conversely, naive Gaussian filters ($\mu \pm 3\sigma$) on raw prices fail due to price non-stationarity and sample variance masking. 

This specification defines a **3-Tier Dynamic and Statistical Bad-Tick Filter** operating on rolling log-return Modified Z-Scores ($MAD$) to automatically identify, sanitize, and audit anomalies across historical backtesting and live data streams.

---

## 2. Proposed Architecture Changes

```mermaid
graph TD
    subgraph Market Ingestion Layer
        Loader["HistoricalDataLoader.load_data()"]
        Cache["HistoricalCache._init_db() / store()"]
        LiveService["MarketDataService.get_latest_price()"]
    end

    subgraph Bad-Tick Filter Engine ["src/market/bad_tick_filter.py"]
        T1["Tier 1: Physical & Statutory Validator (P > 0, BIST ±10%)"]
        T2["Tier 2: Rolling Log-Return MAD Calculator (Modified Z-Score)"]
        T3["Tier 3: Temporal Reversion & Split Disambiguator (3-Point Test)"]
    end

    subgraph Persistence & Audit Layer
        AnomalyRepo["PriceAnomalyRepository (SQLite)"]
        CleanView["Clean Continuous PricePoint Series"]
    end

    Loader --> T1 --> T2 --> T3
    Cache --> T1
    LiveService --> T1 --> T2
    T3 -->|Sanitized PricePoint Series| CleanView
    T3 -->|Anomalies & Split Candidates| AnomalyRepo
```

### Modified Modules
1. **[`src/core/models.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/core/models.py)**:
   - Introduce `AnomalyType` enum (`SINGLE_DAY_SPIKE`, `STATUTORY_VIOLATION`, `MULTI_DAY_ANOMALY`, `UNRECORDED_SPLIT`).
   - Introduce `AnomalyResolution` enum (`AUTO_CORRECTED`, `QUARANTINED`, `CONFIRMED_SPLIT`, `FEED_HALTED`).
   - Introduce `PriceAnomalyRecord` dataclass.
2. **[`src/market/bad_tick_filter.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/bad_tick_filter.py) [NEW]**:
   - Implement `ModifiedZScoreCalculator` (rolling log-returns with taxonomy priors).
   - Implement `TemporalReversionAnalyzer` (3-point lookahead reversion test).
   - Implement `BadTickFilter` service coordinating Tier 1, 2, and 3 validation.
3. **[`src/persistence/adapters/sqlite_adapter.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/persistence/adapters/sqlite_adapter.py)**:
   - Add `price_anomalies` table and schema creation.
   - Implement `PriceAnomalyRepositoryPort` methods: `save_anomalies()`, `get_anomalies_by_asset()`, `get_unresolved_quarantines()`.
4. **[`src/backtest/data_loader.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/data_loader.py)**:
   - Integrate `BadTickFilter.clean_series()` during in-memory preloading so all backtest strategies run on verified clean continuous series.
5. **[`src/market/historical_cache.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/market/historical_cache.py)**:
   - Integrate `BadTickFilter` to filter dirty ticks before writing to disk cache.

---

## 3. Interface Definitions

### 3.1 Data Models (`src/core/models.py`)

```python
from enum import Enum
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


class AnomalyType(str, Enum):
    SINGLE_DAY_SPIKE = "SINGLE_DAY_SPIKE"
    STATUTORY_VIOLATION = "STATUTORY_VIOLATION"
    MULTI_DAY_ANOMALY = "MULTI_DAY_ANOMALY"
    UNRECORDED_SPLIT = "UNRECORDED_SPLIT"


class AnomalyResolution(str, Enum):
    AUTO_CORRECTED = "AUTO_CORRECTED"
    QUARANTINED = "QUARANTINED"
    CONFIRMED_SPLIT = "CONFIRMED_SPLIT"
    FEED_HALTED = "FEED_HALTED"


@dataclass
class PriceAnomalyRecord:
    id: str
    asset_code: str
    asset_type: AssetType
    anomaly_date: date
    raw_price: Decimal
    imputed_price: Decimal
    z_score: float
    anomaly_type: AnomalyType
    resolution: AnomalyResolution
    details: str
    created_at: datetime
```

### 3.2 Bad-Tick Filter Interface (`src/market/bad_tick_filter.py`)

```python
class BadTickFilter:
    def __init__(
        self,
        window_size: int = 30,
        max_consecutive_errors: int = 5,
        split_tolerance_pct: float = 0.01,
    ) -> None: ...

    def clean_series(
        self,
        asset_code: str,
        asset_type: AssetType,
        series: list[PricePoint],
    ) -> tuple[list[PricePoint], list[PriceAnomalyRecord]]:
        """Cleans a full historical price series using bidirectional temporal verification.
        
        Returns:
            sanitized_series: Continuous series with bad ticks forward-filled.
            anomalies: List of all detected and audited anomalies.
        """
        ...

    def validate_streaming_tick(
        self,
        asset_code: str,
        asset_type: AssetType,
        tick_date: date,
        raw_price: Decimal,
        recent_history: list[PricePoint],
    ) -> tuple[Decimal, PriceAnomalyRecord | None]:
        """Validates an incoming single-day streaming tick without future lookahead.
        
        Returns:
            effective_price: The safe price to use for trading (raw if valid, forward-fill if quarantined).
            anomaly_record: The anomaly record if flagged, else None.
        """
        ...
```

---

## 4. Mathematical Formulation & Outlier Detection Logic

### 4.1 Rolling Log-Returns & Modified Z-Score
For price series $(P_0, P_1, \dots, P_T)$, compute log-returns:
$$r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)$$

Over rolling window of size $N=30$ trading days preceding $t$:
$$M_t = \text{median}(r_{t-N \dots t-1})$$
$$\text{MAD}_t = \text{median}\left(|r_i - M_t|\right)_{i=t-N \dots t-1}$$

If $\text{MAD}_t = 0$ (e.g. zero variance in pegged asset) or $N < 10$, substitute the empirical prior $\text{MAD}_{prior}$:
- Money Market Funds (`PPF`) / FX: $\text{MAD}_{prior} = 0.0005$
- Fixed Income / Bond Funds: $\text{MAD}_{prior} = 0.0020$
- Equity / Mutual Funds: $\text{MAD}_{prior} = 0.0120$
- Commodities / Crypto: $\text{MAD}_{prior} = 0.0250$

The Modified Z-score is computed as:
$$\text{Modified } Z_t = \frac{0.6745 \cdot |r_t - M_t|}{\max(\text{MAD}_t, \text{MAD}_{prior})}$$

### 4.2 Taxonomy Anomaly Multipliers
An anomaly is triggered if $\text{Modified } Z_t > Z_{threshold}(\text{AssetType})$:
- `AssetType.MONEY_MARKET`: $Z_{thresh} = 3.5$
- `AssetType.TEFAS_FUND` / `AssetType.BES_FUND`: $Z_{thresh} = 5.0$
- `AssetType.COMMODITY` / `AssetType.CRYPTO` / `AssetType.FOREX`: $Z_{thresh} = 6.5$
- `AssetType.EQUITY` (BIST): Physical threshold $|r_t| > \ln(1 + 0.105) \approx 0.0998$ ($\pm 10.5\%$ daily change).

### 4.3 Bidirectional Temporal Disambiguation (Historical Mode)
When $P_t$ is flagged at index $t$:
1. **Single-Day Spike**:
   $$| \ln(P_{t+1} / P_{t-1}) | < \text{Tolerance} \quad \text{and} \quad | \ln(P_t / P_{t-1}) | \ge \text{Threshold}$$
   $\rightarrow$ Action: Set $P_t = P_{t-1}$ (`AUTO_CORRECTED`), record `SINGLE_DAY_SPIKE`.
2. **Corporate Action Split Candidate**:
   $$P_t \approx P_{t+1} \quad \text{with} \quad \frac{P_{t-1}}{P_t} \in \{2, 5, 10, 50, 100, 1000, 10000\} \pm 1\%$$
   $\rightarrow$ Action: Record `UNRECORDED_SPLIT`, auto-apply backward factor adjustment $P_{0 \dots t-1} / \text{factor}$.
3. **Multi-Day Bad Run**:
   If consecutive bad ticks $k \le 5$, forward-fill $P_{t \dots t+k} = P_{t-1}$. If $k > 5$, raise `FEED_HALTED`.

---

## 5. Test Seams and Acceptance Criteria

### Unit Tests (`tests/unit/test_bad_tick_filter.py`)
- **AC-1 (Physical Invariance)**: Reject non-positive prices ($P \le 0$).
- **AC-2 (BIST Statutory Bound)**: Reject BIST equity daily price jumps exceeding $\pm 10.5\%$.
- **AC-3 (Single-Day Spikes)**: Verify synthetic 1-day spikes (e.g. GLD 1100 -> 0.117 -> 1105) are forward-filled to 1100 without altering surrounding points.
- **AC-4 (Taxonomy Adaptive Sensitivities)**: Verify that a 2% daily move flags a Money Market Fund ($Z > 3.5$) but passes a Commodity Fund ($Z < 6.5$).
- **AC-5 (Split Disambiguation)**: Verify a 10,000:1 drop on `TI3` without next-day reversion is classified as `UNRECORDED_SPLIT` and not an isolated bad tick.
- **AC-6 (Prior Warm-Up)**: Verify that when $N < 10$, empirical MAD priors successfully catch decimal shift errors on new assets.
- **AC-7 (Multi-Day Run Limit)**: Verify that 6 consecutive bad ticks triggers `FEED_HALTED` error.

### Integration Tests (`tests/integration/test_bad_tick_integration.py`)
- **AC-8 (End-to-End DataLoader Integration)**: Feed corrupted database cache rows through `HistoricalDataLoader.load_data()` and verify all output price vectors are sanitized and logged to `price_anomalies`.

---

## 6. Migration & Persistence Plan

### SQLite Schema Migration (`src/persistence/adapters/sqlite_adapter.py`)
Add table definition in `_init_db()`:
```sql
CREATE TABLE IF NOT EXISTS price_anomalies (
    id TEXT PRIMARY KEY,
    asset_code TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    anomaly_date TEXT NOT NULL,
    raw_price TEXT NOT NULL,
    imputed_price TEXT NOT NULL,
    z_score REAL NOT NULL,
    anomaly_type TEXT NOT NULL,
    resolution TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_price_anomalies_asset_date 
ON price_anomalies(asset_code, anomaly_date);
```

---

## 7. Quality Gates & Verification Matrix

- **Package Manager**: `uv`
- **Linter**: `uv run ruff check .` (0 errors)
- **Type Checker**: `uv run mypy src` (0 errors in strict mode)
- **Test Suite & Coverage**: `uv run pytest --cov=src --cov-fail-under=68` ($\ge 68\%$ coverage)
- **Knowledge Graph**: `graphify update .`

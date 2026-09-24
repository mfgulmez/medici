# 0007 - Dynamic and Statistical Bad-Tick Filtering Protocol

**Status**: Accepted  
**Date**: 2026-08-20  

## Context
Market data adapters in Medici ingest prices from diverse third-party sources (TEFAS, BIST, TCMB, EVDS, Yahoo Finance). Inherent upstream data anomalies include:
1. Misplaced decimal points, transposed digits, and null/zero ticks.
2. Multi-market component synchronization dropouts on market holidays.
3. Unannounced corporate actions (fund unit splits, reverse splits) appearing as artificial 99%+ price crashes.

Static hardcoded threshold filters (e.g. `price < 500 TL` for gold) only protect specific historically known bugs and fail to protect the broader universe of equities, mutual funds, FX, and macro indices. Conversely, naive Gaussian ($Z = \frac{x-\mu}{\sigma}$) outlier detection suffers from variance masking and false positives due to heavy-tailed financial returns and non-stationary price series.

## Decision

We establish an institutional 3-Tier dynamic and statistical bad-tick filter operating on rolling log-returns across both batch historical loading and live streaming ingestion.

### 1. Mathematical Model (Rolling Log-Return Modified Z-Score)
Log-returns are computed as:
$$r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)$$

Across a rolling window of $N=30$ trading days:
$$\text{Median}(r) = \text{median}(r_{t-N \dots t})$$
$$\text{MAD}(r) = \text{median}\left(|r_i - \text{Median}(r)|\right)$$
$$\text{Modified } Z_t = \frac{0.6745 \cdot |r_t - \text{Median}(r)|}{\text{MAD}(r)}$$

### 2. Multi-Tier Filtering Protocol
- **Tier 1: Physical & Statutory Invariance**:
  - $P_t > 0$ strictly enforced.
  - BIST Spot Equities: Statutory daily trading band is $\pm 10.0\%$. Any single-day price movement $|r_t| > 10.5\%$ is rejected as a data error or routed to corporate action analysis.
- **Tier 2: Taxonomy-Adaptive Statistical Thresholds**:
  - Money Market Funds (`PPF`) & FX: Threshold $= 3.5 \times \text{MAD}$ (Prior $\text{MAD} = 0.0005$ when $N < 30$).
  - Mutual Funds (TEFAS): Threshold $= 5.0 \times \text{MAD}$ (Prior $\text{MAD} = 0.0120$ when $N < 30$).
  - Commodities, Crypto & Hedge Funds: Threshold $= 6.5 \times \text{MAD}$ (Prior $\text{MAD} = 0.0250$ when $N < 30$).
- **Tier 3: Persistence vs. Reversion Disambiguation**:
  - **Single-Day Spike (Bad Tick)**: $P_{t-1} \approx P_{t+1}$ and $|r_t| \ge \text{Threshold}$. Corrected by forward-filling $P_t = P_{t-1}$.
  - **Structural Step Drop (Corporate Action Candidate)**: $P_t \approx P_{t+1}$ with non-reversion. If the price ratio $P_{t-1}/P_t$ approximates a standard round split integer ($\pm 1\%$), flag as an `UNRECORDED_SPLIT_CANDIDATE`.
  - **Consecutive Error Bound**: Allow up to $K=5$ consecutive days of forward-fill before raising a hard `DATA_FEED_STALE_OR_HALTED` error.

### 3. Dual Operational Modes
- **Batch / Historical Backtest Ingestion**: Uses bidirectional 3-point temporal verification ($P_{t-1}, P_t, P_{t+1}$) to sanitize series before cache storage.
- **Live Incremental Stream Ingestion**: Flags anomalies into provisional `QUARANTINE` status, forward-filling $P_{t-1}$ for execution safety while awaiting $T+1$ reconciliation.

### 4. Audit Trail
All detected anomalies are recorded in SQLite `price_anomalies` table preserving raw prices, imputed prices, Modified Z-scores, and classification categories for regulatory and quantitative auditing.

## Consequences

### Positive
- Prevents multi-million/billion lira distorted trade executions and blown backtests.
- Automatically handles new funds and equities without manual static thresholds.
- Preserves raw data integrity through non-destructive imputation and transparent audit logging.
- Distinguishes isolated feed corruptions from genuine corporate actions.

### Negative / Trade-offs
- Adds a small computational overhead on initial historical series preloading ($O(M \cdot N)$ vectorized over asset history).
- Requires a 30-day warm-up window or taxonomy variance priors for newly listed instruments.

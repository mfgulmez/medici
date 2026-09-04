# ADR 0024: Multi-Dimensional Alpha, Volume-Flow Gating, and Sector-Neutral Fundamental Factor Scoring

**Status**: Accepted  
**Date**: 2026-09-04  
**Context**: Institutional audit of Medici signal generation and factor alpha architecture.

---

## 1. Context

In `analysis_results.md`, forensic review revealed that Medici's strategy engine relied entirely on single-dimension price/time technical indicators:
1. **Gap A1**: Zero volume-based technical indicators existed in `TechnicalIndicators`. Volume flowed strictly to the slippage model in `simulator.py`, leaving breakout signals vulnerable to low-volume institutional traps.
2. **Gap A2**: While `ISBankFetcher` fetched P/E (F/K) and P/B (PD/DD), and `StatementScraperPort` existed, no signal rules consumed fundamental valuation metrics.
3. **Gap A5**: `UniverseScreener` supported only single-factor sorting (`momentum` or `inverse_vol`), preventing multi-factor risk-premia harvesting.

Institutional quantitative equity standards (AQR, MSCI Barra, Fama-French) require multi-dimensional alpha: technical timing confirmed by volume flow, anchored by fundamental value.

---

## 2. Decisions

### D1: Volume Indicator Suite & Hybrid Gating Architecture
1. **Core Volume Indicators** added to `TechnicalIndicators` (`src/signals/indicators.py`):
   - **VWAP (Volume-Weighted Average Price)**: Intraday and rolling daily execution benchmark.
   - **OBV (On-Balance Volume)**: Cumulative volume momentum testing institutional accumulation vs distribution.
   - **MFI (Money Flow Index)**: 14-period volume-weighted momentum oscillator (0–100).
2. **Hybrid Confluence Architecture**:
   - **Embedded Volume Gate**: Entry rules (`SMACrossoverRule`, `DipBuyRule`) require volume confirmation ($V_t \ge 0.80 \times \text{SMA}_{20}(V)$) to avoid false breakouts. Signals failing volume confirmation suffer a confidence haircut (-30%).
   - **Independent `MoneyFlowRule`**: Emits high-conviction entry signals when MFI is deeply oversold ($< 20$) with positive OBV divergence (institutional absorption).

### D2: Sector-Neutral Cross-Sectional Fundamental Z-Scoring
1. To avoid structural sector biases (e.g. banking permanently low P/E vs technology high P/E), valuation metrics shall be transformed into **Earnings Yield** ($E/P = 1 / (P/E)$) and **Book-to-Market** ($B/P = 1 / (P/B)$).
2. Valuation scores shall be normalized using robust sector-relative Modified Z-Scores:
   $$Z_{i,s} = \frac{X_{i,s} - \text{Median}_s}{\text{MAD}_s \times 1.4826}$$
3. **Fundamental Quality-Value Rule (`FundamentalValueRule`)**: Evaluates sector-relative valuation. High-conviction entry requires $Z_{i,s} \ge 0.0$ (above median value for the sector peer group).

### D3: Composite Multi-Factor Screener
`UniverseScreener.rank_assets()` shall support `"composite"` ranking combining three negatively-correlated factors:
$$S_i = \frac{1}{3} Z(\text{Momentum}_{90\text{d}}) + \frac{1}{3} Z(\text{LowVol}_{60\text{d}}) + \frac{1}{3} Z(\text{EarningsYield})$$
Assets are selected under MSCI hysteresis banding ($K + B$) to minimize portfolio turnover.

---

## 3. Consequences

### Positive
- Filters out low-volume false breakouts, directly reducing slippage drag and whipsaw losses.
- Diversifies alpha across three distinct, uncorrelated dimensions: Technical (Timing), Volume (Participation), and Fundamentals (Valuation).
- Eliminates arbitrary absolute P/E thresholds in favor of sector-neutral quantitative factor scoring.

### Negative / Trade-offs
- Requires daily volume and fundamental financial ratio caches to be fully hydrated prior to morning signal runs.
- Equities with missing financial ratios fall back to pure technical/volume rules with neutral factor scores.

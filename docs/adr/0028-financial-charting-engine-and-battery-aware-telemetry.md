# 0028 - Financial Charting Engine Standardization and Battery-Aware Telemetry

**Status**: Accepted  
**Date**: 2026-09-04  

## Context
1. **Canvas Performance Overhead**: The portfolio 30-day performance trend was rendered using `Chart.js` with Bezier curve smoothing. In mobile and touch-constrained environments, `Chart.js` introduces unnecessary CPU/GPU overhead, lacks native multi-touch pinch-to-zoom gestures, and struggles with high-density financial time-series.
2. **Mobile Battery and Bandwidth Depletion**: Components including `Header` and `KillSwitchControl` execute aggressive HTTP polling (intervals of 10s and 30s) indiscriminately, even when the browser tab is hidden or minimized. This drains mobile device batteries and consumes cellular data.

## Decision
We enforce the following performance and runtime standards:

1. **Lightweight Charts Standardization**:
   - All financial time-series visualizations (Portfolio Performance History, Price History Charts, and Backtest Equity Curves) are standardized strictly on TradingView's **`lightweight-charts`** engine.
   - Leverages hardware-accelerated canvas rendering, native mobile touch gestures (pan, pinch-to-zoom, touch crosshairs), and sub-millisecond redraw latency.
   - `Chart.js` usage is strictly constrained to the categorical `Asset Allocation` donut chart.

2. **Visibility-Aware Polling Governance**:
   - All TanStack Query polling intervals across the application enforce `refetchIntervalInBackground: false`.
   - Polling ceases immediately when `document.hidden === true`.
   - Upon window/tab focus, queries automatically perform an immediate stale-while-revalidate update (`refetchOnWindowFocus: true`).

## Consequences

### Positive
- **Fluid Touch UX**: 60 FPS interaction on mobile devices with native multi-touch zooming and precise crosshair inspections.
- **Resource Efficiency**: Eliminates background battery drain and unnecessary cellular data consumption when the app is minimized.
- **Consistency**: Visual chart styles align with institutional trading platforms (TradingView / Bloomberg).

### Negative / Trade-offs
- Lightweight Charts requires explicit pixel or percentage container measurement observers (`ResizeObserver`).

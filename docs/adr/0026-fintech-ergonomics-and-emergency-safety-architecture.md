# 0026 - Fintech Ergonomics, Emergency Safety Architecture, and Responsive Hierarchy

**Status**: Accepted  
**Date**: 2026-09-04  

## Context
A comprehensive UI/UX and visual audit of the Medici investment platform revealed critical usability and conversion shortcomings across desktop and mobile viewports:
1. **Algorithmic Kill-Switch Alert Fatigue**: The emergency halt control was implemented as a dominant, high-contrast red callout spanning the top of the dashboard. While compliant in intent, its permanent alarm state violates human-computer interaction (HCI) safety standards (ISO 9241-110), inducing cognitive desensitization and visual fatigue during normal operations. Conversely, completely hiding the switch behind sub-menus violates institutional algorithmic trading mandates (MiFID II RTS 6 Article 12, SEC Rule 15c3-5) requiring immediate 1-click execution halt capability.
2. **Mobile Thumb Zone Failure**: On mobile viewports (e.g. 390px iPhone width), horizontal desktop navigation buttons overflow off-screen, rendering trade execution, synchronization, and tier upgrade actions inaccessible. Defaulting to a top-right hamburger drawer violates Steven Hoober's Thumb Zone ergonomics and industry standards (TradingView, Bloomberg, Interactive Brokers), where core portfolio monitoring and execution must reside within one-handed lower-screen thumb reach.
3. **Data Truncation and Decimal Noise**: Tabular rendering of 7 columns on mobile forces horizontal clipping of profit/loss metrics. Stock prices are rendered with 4 fractional decimals (`342,0000 ₺`), introducing cognitive clutter for standard BIST equities.

## Decision
We establish the following architectural and interface standards:

1. **Persistent Header Safety Pill**:
   - The Kill-Switch is decoupled from the main dashboard body and integrated globally into the primary navigation header as a `Persistent Header Safety Pill`.
   - **Nominal State (`tripped: false`)**: Displays a compact, subdued indicator (`[🟢 Sistem Nominal | Emniyet Kilidi]`). Clicking opens a high-friction confirmation modal requiring a **Slide-to-Confirm** gesture or a 1.5-second hold to prevent fat-finger trips.
   - **Tripped State (`tripped: true`)**: Instantly expands a persistent global emergency banner across the top of all pages, accompanied by high-contrast red alerts and 1-click resumption controls.

2. **Mobile Persistent Bottom Tab Bar & Quick-Action FAB**:
   - The desktop navigation header collapses cleanly on mobile to brand logo + safety pill + profile avatar.
   - Core mobile navigation is transitioned to a **5-Tab Persistent Bottom Navigation Bar** placed in the natural thumb zone:
     1. `Portföy` (Dashboard / Holdings / PnL)
     2. `Sinyaller` (Active Alpha Signals / KAP)
     3. `Piyasa` (Market Overview / BIST / TEFAS / FX)
     4. `Backtest` (Simulations & Optimizer)
     5. `Daha Fazla` (Sync, Strategies, Settings, Subscriptions)
   - A floating action button (FAB) or elevated center action is reserved exclusively for `Hızlı İşlem (Quick Log Trade)`.

3. **Progressive Disclosure Card Lists for Mobile**:
   - Multi-column tables (`HoldingsTable`, `TradeHistoryTable`) adaptively switch to **Progressive Disclosure Lists** below `sm` (640px) breakpoints.
   - The default card state displays essential decision metrics: Ticker, Asset Category, Current Value, and Net PnL (₺ and %). Secondary metrics (cost basis, clearing valör, historical trade notes) expand on tap.

4. **Asset-Taxonomy Driven Precision Formatting**:
   - Numeric formatters dynamically branch on `AssetTaxonomy`:
     - BIST Equities and Currencies/Gold: strictly 2 decimal places (`minimumFractionDigits: 2, maximumFractionDigits: 2`).
     - TEFAS Mutual Funds: strictly 4 decimal places (`minimumFractionDigits: 4, maximumFractionDigits: 4`).

## Consequences

### Positive
- **Regulatory Compliance & Ergonomics**: Operates in full alignment with MiFID II RTS 6 emergency halt access while eliminating operator alert fatigue.
- **Mobile Usability & CRO**: High-impact actions are instantly accessible in the thumb zone without screen overflow or scroll-traps.
- **Cognitive Clarity**: Data formatting aligns with real-world exchange standards, improving readability and user trust.

### Negative / Trade-offs
- Requires maintaining responsive dual-mode layout components (Table for desktop, Cards for mobile).
- Bottom navigation bar consumes 56-64px of vertical viewport on mobile, requiring careful content scrolling padding (`pb-20`).

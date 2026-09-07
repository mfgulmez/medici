# Engineering Specification: Fintech UX Ergonomics, Responsive Hierarchy & Conversion Hardening

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0026](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0026-fintech-ergonomics-and-emergency-safety-architecture.md), [ADR 0027](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0027-widget-fault-domains-and-reverse-trial-conversion.md), [ADR 0028](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0028-financial-charting-engine-and-battery-aware-telemetry.md), [ADR 0029](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0029-mobile-first-regression-testing-and-viewport-invariance.md), [ADR 0015](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0015-design-token-invariance-and-primitive-alignment.md)  
**Date**: 2026-09-04  

---

## 1. Technical Problem Statement

A thorough visual and automated Playwright audit across Desktop (1440×900) and Mobile (390×844) viewports revealed critical interface regressions, regulatory friction, and conversion-killing barriers in `src/dashboard-client/`:

1. **Mobile Viewport Overflow & Thumb Zone Failure**:
   - [`Layout.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/layout/Layout.tsx#L14) enforces hardcoded `px-8 py-6` padding. On a 390px mobile viewport, 64px is lost to side margins (16.4% of screen width).
   - [`Header.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/layout/Header.tsx#L71) arranges 7 action buttons in an unconstrained horizontal flex row. On mobile, the header expands beyond viewport boundaries, pushing core actions (`+ Quick Log Trade`, `İşCep Sync`, `Planlar`, User Badge, Logout) completely off-screen.
   - Core navigation violates Steven Hoober's **Thumb Zone Ergonomics** by placing interactive controls in the unreachable top-right screen area rather than the natural lower thumb reach zone.
   - Unauthenticated users on `/login` and `/register` see internal app navigation buttons that reload the page and bounce back to login.

2. **Algorithmic Kill-Switch Alert Fatigue**:
   - [`KillSwitchControl.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/strategies/KillSwitchControl.tsx) renders as a dominant, high-contrast red block at the top of the dashboard. While compliant in intent, its permanent alert state violates ISO 9241-110 HCI standards, inducing operator cognitive desensitization during nominal operations.
   - Emergency halt lacks a **Slide-to-Confirm** mechanism, creating fat-finger operational risk during volatile market conditions.

3. **Missing Widget Fault Domains & Runtime Vulnerabilities**:
   - [`Strategies.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/pages/Strategies.tsx#L48) invokes `profiles.find(...)` without defensive array coercions. An unexpected object response from `/api/strategies/profiles` crashes the entire screen into a global React Error Boundary.
   - [`PortfolioOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/PortfolioOverview.tsx#L142) fails to parse disparate date keys (`timestamp` vs `date`), rendering an `Invalid Date` X-axis and broken canvas lines.
   - [`MarketOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/MarketOverview.tsx#L45) calls `Object.entries()` on an array-shaped currency payload, rendering indices `0, 1, 2` and `NaN` prices.

4. **Data Truncation & Formatting Noise**:
   - 7-column tabular layouts in [`HoldingsTable.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/HoldingsTable.tsx) clip essential columns (PnL and Current Price) on mobile screens without scroll affordances.
   - Hardcoded 4-decimal precision (`342,0000 ₺`) in equity prices creates visual noise for standard BIST stocks.

5. **Monetization & Conversion Friction**:
   - [`UpgradeModal.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/modals/UpgradeModal.tsx) displays conflicting state ("Explorer PRO AKTİF") and disables the upgrade button ("Mevcut Planınız") for Free users.
   - Lack of an **Annual Billing Anchor** (%20 discount toggle) and missing trust signals (SSL, 3D Secure, 14-day refund guarantee) degrades subscription conversion velocity.

6. **Desktop-Biased CI Test Matrix**:
   - [`playwright.config.ts`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/playwright.config.ts#L15) tests strictly on Desktop Chrome, allowing mobile layout regressions to pass CI unnoticed.

---

## 2. Proposed Architecture Changes

```
src/dashboard-client/
├── playwright.config.ts                                # [MODIFY] Add Mobile Safari (iPhone 14) test project
├── e2e/
│   ├── mobile-layout.spec.ts                           # [NEW] Assert zero horizontal overflow & touch targets
│   └── visual.spec.ts                                  # [MODIFY] Add mobile viewport snapshot tests
└── src/
    ├── lib/
    │   └── formatters.ts                               # [NEW] Asset-taxonomy aware price & date formatters
    ├── components/
    │   ├── ui/
    │   │   ├── WidgetErrorBoundary.tsx                 # [NEW] Localized fault domain wrapper with retry UI
    │   │   ├── SlideToConfirm.tsx                      # [NEW] Touch/drag slide-to-confirm safety primitive
    │   │   └── BottomTabBar.tsx                        # [NEW] 5-tab persistent mobile bottom bar + FAB
    │   ├── layout/
    │   │   ├── Header.tsx                              # [MODIFY] Persistent safety pill, clean responsive collapse
    │   │   └── Layout.tsx                              # [MODIFY] Responsive padding (px-4 sm:px-6 lg:px-8 pb-20)
    │   ├── dashboard/
    │   │   ├── PortfolioOverview.tsx                   # [MODIFY] Safe date parsing, Lightweight Charts migration
    │   │   ├── MarketOverview.tsx                      # [MODIFY] Array/object resilient currency parsing
    │   │   ├── HoldingsTable.tsx                       # [MODIFY] Dual layout: Desktop Table / Mobile Card List
    │   │   └── TradeHistoryTable.tsx                   # [MODIFY] Dual layout: Desktop Table / Mobile Card List
    │   ├── strategies/
    │   │   └── KillSwitchControl.tsx                   # [MODIFY] Compact safety pill modal & emergency banner
    │   └── modals/
    │       └── UpgradeModal.tsx                        # [MODIFY] Annual billing anchor, dynamic tier CTAs, trust copy
    └── pages/
        ├── Dashboard.tsx                               # [MODIFY] Wrap widgets in WidgetErrorBoundary
        └── Strategies.tsx                              # [MODIFY] Defensive array guard for profiles query
```

---

## 3. Interface Definitions

### A. Asset-Taxonomy Driven Precision Formatter (`src/lib/formatters.ts`)

```typescript
export interface FormatPriceOptions {
  assetType?: 'BIST' | 'TEFAS' | 'CURRENCY' | 'GOLD' | 'IPO' | string;
  currency?: string;
  includeSymbol?: boolean;
}

/**
 * Enforces exchange-standard decimal precision based on AssetTaxonomy:
 * - BIST Equities & Currencies: 2 decimal places (342,00 ₺)
 * - TEFAS Mutual Funds: 4 decimal places (4,2845 ₺)
 */
export function formatAssetPrice(
  value: number | string | null | undefined,
  options: FormatPriceOptions = {}
): string;

/**
 * Resilient date parser resolving timestamp | date | created_at | trade_date
 * Returns fallback empty string or formatted locale date, never 'Invalid Date'.
 */
export function formatDateSafe(
  rawDate: string | number | Date | null | undefined,
  formatOptions?: Intl.DateTimeFormatOptions,
  fallback?: string
): string;
```

### B. Slide-to-Confirm Safety Primitive (`src/components/ui/SlideToConfirm.tsx`)

```typescript
export interface SlideToConfirmProps {
  onConfirm: () => Promise<void> | void;
  isLoading?: boolean;
  label?: string;
  confirmLabel?: string;
  variant?: 'danger' | 'warning' | 'primary';
  className?: string;
}
```

### C. Persistent Bottom Navigation (`src/components/ui/BottomTabBar.tsx`)

```typescript
export interface BottomTabItem {
  id: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  path?: string;
  badgeCount?: number;
  onClick?: () => void;
}

export interface BottomTabBarProps {
  onQuickTradeClick: () => void;
}
```

### D. Upgraded Modal Billing Cycle & Entitlements State (`src/components/modals/UpgradeModal.tsx`)

```typescript
export type BillingInterval = 'monthly' | 'annual';

export interface PlanPricing {
  id: 'free' | 'pro' | 'enterprise';
  title: string;
  monthlyPrice: number;
  annualMonthlyEquivalent: number;
  features: string[];
  recommended?: boolean;
}
```

---

## 4. Detailed Component Specifications

### 4.1. Layout & Header Responsive Architecture

#### [`Layout.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/layout/Layout.tsx)
- Modify root container padding from `px-8 py-6` to `px-4 py-4 sm:px-6 sm:py-6 lg:px-8 max-w-[1600px] mx-auto`.
- Add responsive bottom padding `pb-24 md:pb-6` ensuring mobile content is not occluded by the fixed bottom tab bar.
- Mount `<BottomTabBar onQuickTradeClick={() => openModal('trade')} />` conditionally for authenticated sessions on screen widths `< 768px`.

#### [`Header.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/layout/Header.tsx)
- On `/login` and `/register`, completely hide all dashboard navigation buttons.
- For desktop (`>= 768px`):
  - Centered navigation pill: `Dashboard`, `Backtest`, `Strateji & Risk`.
  - Right utilities: `İşCep Sync`, `💎 Planlar`, `+ Quick Log Trade` (primary highlight).
  - Integrated `Persistent Header Safety Pill` reflecting real-time kill-switch state.
  - User identity badge & logout button.
- For mobile (`< 768px`):
  - Collapse navbar to: Brand Logo (`Medici`) + `Persistent Header Safety Pill` + User Avatar/Tier badge.
  - Relocate all route transitions and action triggers to `<BottomTabBar />`.

### 4.2. Kill-Switch Safety Architecture

#### [`KillSwitchControl.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/strategies/KillSwitchControl.tsx)
- Remove the full-width red card from the main `Dashboard.tsx` content stream.
- Render as a global header component:
  - **Nominal State (`isTripped: false`)**: Subtle emerald indicator `[🟢 Sistem Nominal | Emniyet Kilidi]`. Clicking opens a high-friction confirmation dialog featuring `<SlideToConfirm variant="danger" label="Acil Durdurmak İçin Kaydırın" onConfirm={...} />`.
  - **Tripped State (`isTripped: true`)**: High-priority sticky banner at the very top of `Layout` across all pages (`bg-danger text-white flex items-center justify-between px-4 py-2 text-sm font-bold`). Offers a 1-click `[Acil Durumu Kaldır / Devreye Al]` recovery button with immediate toast notification.

### 4.3. Data Hygiene & Parsing Hardening

#### [`PortfolioOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/PortfolioOverview.tsx)
- Replace direct `p.timestamp` date conversion with `formatDateSafe(p.timestamp || p.date || p.created_at)`.
- Replace `parseFloat(p.total_value)` with fallback numeric coercion `typeof p.total_value === 'number' ? p.total_value : parseFloat(String(p.total_value || 0))`.
- If `performance` array is empty or contains zero valid entries, render `<StateView isEmpty={true} emptyTitle="Performans Geçmişi Yok" emptyMessage="Portföyünüzün 30 günlük getiri eğrisi işlem yaptıkça burada çizilecektir." />`.
- Migrate line chart to TradingView `lightweight-charts` primitive (`TradingChart.tsx`).

#### [`MarketOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/MarketOverview.tsx)
- Defensive branching on `market?.currencies`:
  - If `Array.isArray(market.currencies)`: Map array items directly (`item.code`, `item.name`, `item.current_price ?? item.price`).
  - If `typeof market.currencies === 'object'`: Map via `Object.entries()`.
- Apply `formatAssetPrice(item.price, { assetType: 'CURRENCY' })` ensuring zero `NaN` occurrences.

#### [`Strategies.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/pages/Strategies.tsx)
- Wrap profile derivation in array guards:
  ```typescript
  const safeProfiles = Array.isArray(profiles) ? profiles : [];
  const activeSelectedId =
    selectedProfileId ||
    safeProfiles.find((p) => p.status === 'STAGED')?.id ||
    safeProfiles[0]?.id ||
    '';
  ```

### 4.4. Mobile Progressive Disclosure Lists

#### [`HoldingsTable.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/HoldingsTable.tsx)
- Dual-mode layout using Tailwind breakpoints:
  - **Desktop (`hidden sm:block`)**: Standard 7-column table with `formatAssetPrice`.
  - **Mobile (`block sm:hidden`)**: Stacked cards rendering:
    - **Header**: Ticker (e.g. `THYAO`) + Asset Type badge (`BIST`) on left; Total Position Value (`₺513.000,00`) on right.
    - **Sub-row**: Quantity × Current Price (`1.500 Adet @ 342,00 ₺`) on left; Net PnL value and percentage (`+₺92.250,00 (+21.92%)` in green/red) on right.
    - **Collapsible Detail Tray**: Cost basis, clearing valör (`T+2`), and inline action buttons (`Alış`, `Satış`).

### 4.5. Conversion Rate Optimization (CRO) in `UpgradeModal.tsx`

- **Annual Billing Anchor**:
  - Pill toggle: `Aylık Faturalama` vs `Yıllık Faturalama (%20 İndirimli)`.
  - Monthly: `999 ₺ / ay`.
  - Annual: `799 ₺ / ay` (billed annually at `9.588 ₺ / yıl` - save `2.400 ₺`).
- **Dynamic Tier CTA Logic**:
  - If user tier is `pro` and subscription active: Show `Mevcut Planınız (Yönet)`.
  - If user tier is `free` or `trial`: Pro card displays high-contrast gradient CTA `Hemen Pro'ya Yükselt` (unlocked).
- **Trust & Friction Minimization**:
  - Explicit trust footer: `🔒 256-bit SSL ve 3D Secure ile Güvenli Ödeme`.
  - Risk reversal copy: `İstediğiniz an tek tıkla iptal edebilirsiniz • 14 gün koşulsuz iade garantisi`.

---

## 5. Test Seams and Acceptance Criteria

### 5.1. Automated Unit & Component Tests (`tests/` & Vitest)

| Component | Target File | Test File | Test Case |
| :--- | :--- | :--- | :--- |
| `formatAssetPrice` | `src/lib/formatters.ts` | `src/lib/__tests__/formatters.test.ts` | Formats BIST to 2 decimals, TEFAS to 4 decimals, handles null/NaN. |
| `formatDateSafe` | `src/lib/formatters.ts` | `src/lib/__tests__/formatters.test.ts` | Gracefully parses ISO strings, date objects, returns fallback on invalid dates. |
| `WidgetErrorBoundary` | `src/components/ui/WidgetErrorBoundary.tsx` | `src/components/ui/__tests__/WidgetErrorBoundary.test.tsx` | Traps child throw, renders localized fallback, triggers retry callback without global unmount. |
| `BottomTabBar` | `src/components/ui/BottomTabBar.tsx` | `src/components/ui/__tests__/BottomTabBar.test.tsx` | Renders 5 tabs, triggers `onQuickTradeClick` upon FAB click. |
| `UpgradeModal` | `src/components/modals/UpgradeModal.tsx` | `src/components/modals/__tests__/UpgradeModal.test.tsx` | Toggles annual/monthly billing, calculates %20 discount, unlocks CTA for free tier. |

### 5.2. Playwright E2E Multi-Viewport Matrix (`e2e/`)

#### Configuration (`playwright.config.ts`)
```typescript
projects: [
  {
    name: 'Desktop Chrome',
    use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
  },
  {
    name: 'Mobile Safari',
    use: { ...devices['iPhone 14'] },
  },
]
```

#### Acceptance Test Cases (`e2e/mobile-layout.spec.ts`)
1. **Zero Horizontal Overflow Invariance**:
   - Navigate to `/`, `/backtest`, `/strategies`, `/login`, `/register` under `Mobile Safari`.
   - Assert `document.documentElement.scrollWidth <= document.documentElement.clientWidth` across all pages.
2. **Touch Target Accessibility**:
   - Assert all navigation buttons and modal triggers have bounding box $\ge 44 \times 44\text{ px}$.
3. **Emergency Kill-Switch Invariance**:
   - Click safety pill -> Confirm modal renders Slide-to-Confirm -> Trip switch -> Assert sticky red emergency banner appears on all routes.

---

## 6. Migration & Safe Deployment Plan

1. **Phase 1: Foundations & Formatting Primitives**
   - Create `src/lib/formatters.ts` and `src/components/ui/WidgetErrorBoundary.tsx`.
   - Add unit tests verifying zero `Invalid Date` and taxonomy-specific decimal rounding.
2. **Phase 2: Component Hardening & Resilience**
   - Refactor `PortfolioOverview.tsx`, `MarketOverview.tsx`, and `Strategies.tsx` with defensive coercions and localized fault domains.
3. **Phase 3: Responsive Ergonomics & Layout Refactor**
   - Update `Layout.tsx` and `Header.tsx`.
   - Introduce `BottomTabBar.tsx` and `SlideToConfirm.tsx`.
   - Implement mobile progressive disclosure cards in `HoldingsTable.tsx` and `TradeHistoryTable.tsx`.
4. **Phase 4: Conversion & Monetization Hardening**
   - Refactor `UpgradeModal.tsx` with annual billing anchor and unlocked CTA states.
5. **Phase 5: Playwright Multi-Viewport Verification**
   - Update `playwright.config.ts` and run full E2E test suite across Desktop and Mobile Safari projects.

---

## 7. Dependency Analysis

- **External Dependencies**: Zero new npm packages required. Leverages existing installed dependencies:
  - `@radix-ui/react-dialog`, `@radix-ui/react-tabs`
  - `framer-motion` (for slide-to-confirm drag physics)
  - `lucide-react` (for mobile bottom bar icons)
  - `lightweight-charts` (already in `package.json` v5.2.0)
  - `@playwright/test`
- **Internal Coupling**: Backward compatible with all existing backend endpoints (`/api/portfolio`, `/api/strategies/profiles`, `/api/subscription/plans`).

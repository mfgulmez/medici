# Engineering Specification: UI Design Token Invariance, Radix UI Alignment & 4-State Lifecycle Contracts

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0015](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0015-design-token-invariance-and-primitive-alignment.md), [ADR 0011](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0011-frontend-performance-attribution-and-auditability.md), [ADR 0001](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0001-security-hardening-and-multi-user-iam.md)  
**Date**: 2026-09-03  

---

## 1. Technical Problem Statement

A full-codebase audit of `src/dashboard-client/src/` revealed significant architectural drift, styling fragmentation, and missing runtime state lifecycles:

1. **Hardcoded Styling & Design Token Bypasses**:
   - Over **120+ instances** of raw Hex (`#3B82F6`, `#CBD5E1`, `#161b22`, `#dc2626`, `#059669`, `#d97706`, `#22C55E`, `#8B5CF6`) and RGBA literals scattered across component files.
   - Over **20+ blocks** of raw inline `style={{ ... }}` objects, including **65+ lines** of hardcoded CSS in [`BacktestForm.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/BacktestForm.tsx#L572-L639) inside `react-select`.
   - Over **90+ instances** of raw CSS variable syntax inside Tailwind classnames (`bg-[var(--color-primary)]`, `border-[var(--color-card-border)]`, `text-[var(--color-text-main)]`) bypassing Tailwind CSS v4 `@theme` utility tokens.
   - Over **150+ arbitrary bracket classes** (`text-[10px]`, `text-[11px]`, `text-[13px]`, `bg-[rgba(...)]`, `shadow-[...]`, `h-[3px]`, `min-h-[85vh]`).

2. **Typography Scale & Hierarchy Inconsistencies**:
   - Heading font split between `font-['Outfit']` string literals ([`Modal.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/Modal.tsx#L22), [`ErrorBoundary.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/ErrorBoundary.tsx#L49), [`NotFound.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/pages/NotFound.tsx#L8)) and the tokenized `font-heading` utility class.
   - Arbitrary pixel font sizes (`text-[8px]`, `text-[9px]`, `text-[10px]`, `text-[11px]`, `text-[13px]`) used instead of standardized typographic scale tokens (`text-2xs`, `text-xs`, `text-sm`, `text-base`).
   - Mismatched tracking and letter-spacing (`tracking-widest` vs `tracking-wider` vs `tracking-tight`) across identical table header and card title elements.

3. **Incomplete 4-State Component Lifecycles**:
   - **18 component surfaces** lack explicit 4-state lifecycle handling (**Loading**, **Error**, **Empty**, **Data**).
   - Core widgets ([`HoldingsTable.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/HoldingsTable.tsx), [`ActiveSignals.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/ActiveSignals.tsx), [`KapDisclosures.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/KapDisclosures.tsx), [`MarketOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/MarketOverview.tsx), [`PortfolioOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/PortfolioOverview.tsx), [`TradeHistoryTable.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/TradeHistoryTable.tsx)) do not handle query errors or provide recovery triggers.
   - [`TradingChart.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/TradingChart.tsx) and [`UnderwaterChart.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/UnderwaterChart.tsx) render unstyled light-theme error containers (`bg-red-100 text-red-500`) in a dark dashboard.
   - [`ReturnStats.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/ReturnStats.tsx), [`Heatmap.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/Heatmap.tsx), and [`TradeLogTable.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/TradeLogTable.tsx) lack loading skeleton states.

4. **Radix UI & Accessibility Misalignment**:
   - [`Modal.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/ui/Modal.tsx) violates Radix UI a11y requirements by omitting `<Dialog.Description>` and using a raw inline SVG for close button.
   - Multiple ad-hoc button tab bars ([`MarketOverview.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/dashboard/MarketOverview.tsx), [`SyncModal.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/modals/SyncModal.tsx), [`Backtest.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/pages/Backtest.tsx)) bypass `@radix-ui/react-tabs`.
   - [`OptimizerResults.tsx`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/src/components/backtest/results/OptimizerResults.tsx#L271) renders a custom, unportalized modal box (`bg-[#161b22]`).

---

## 2. Proposed Architecture Changes

```
src/dashboard-client/
├── src/
│   ├── index.css                               # [REFACTOR] Full Tailwind v4 @theme token expansion
│   ├── lib/
│   │   ├── utils.ts                            # [ENHANCE] cn helper, getThemeColor, number formatters
│   │   └── chartTheme.ts                       # [NEW] Canvas chart theme provider & hook
│   ├── hooks/
│   │   ├── useChartTheme.ts                    # [NEW] Typed reactive theme hook for Lightweight Charts & Chart.js
│   │   └── useDashboardData.ts                 # [ENHANCE] Add useBistDetail, useFundDetail declarative queries
│   ├── components/
│   │   ├── ui/
│   │   │   ├── Button.tsx                      # [REFACTOR] Tokenized variants, zero hardcoded hex/rgba
│   │   │   ├── Card.tsx                        # [REFACTOR] Slot composition: Header, Title, Content, Value, Footer
│   │   │   ├── Modal.tsx                       # [REFACTOR] Radix Dialog a11y, Dialog.Description, Lucide icon
│   │   │   ├── Tabs.tsx                        # [NEW] Reusable Radix Tabs primitive wrapper
│   │   │   ├── Badge.tsx                       # [NEW] Standardized semantic status badge matrix
│   │   │   ├── StateView.tsx                   # [NEW] 4-state lifecycle orchestrator (Loading/Error/Empty/Data)
│   │   │   ├── Skeleton.tsx                    # [ENHANCE] Semantic surface colors, variant dimension presets
│   │   │   ├── ErrorBoundary.tsx               # [REFACTOR] Tokenized dark theme, font-heading, Button primitive
│   │   │   ├── ReturnStats.tsx                 # [REFACTOR] Semantic tokens, skeleton loading state
│   │   │   ├── Heatmap.tsx                     # [REFACTOR] CSS color-mix tokens, skeleton state
│   │   │   ├── TradeLogTable.tsx               # [REFACTOR] Tokenized badges, Button pagination, skeleton state
│   │   │   ├── TradingChart.tsx                # [REFACTOR] useChartTheme hook, dark error state
│   │   │   ├── UnderwaterChart.tsx             # [REFACTOR] useChartTheme hook, dark error state
│   │   │   └── Select.tsx                      # [NEW] Tokenized ComboboxSelect wrapping react-select
│   │   ├── dashboard/
│   │   │   ├── ActiveSignals.tsx               # [REFACTOR] StateView integration, tokenized hover glows
│   │   │   ├── HoldingsTable.tsx               # [REFACTOR] StateView integration, text-2xs, zero PnL token
│   │   │   ├── KapDisclosures.tsx              # [REFACTOR] StateView integration, tokenized surfaces
│   │   │   ├── MarketOverview.tsx              # [REFACTOR] Radix Tabs, StateView, Badge primitive
│   │   │   ├── PortfolioOverview.tsx           # [REFACTOR] StateView, useChartTheme, Lucide Clock icon
│   │   │   ├── PriceHistoryChart.tsx           # [REFACTOR] Skeleton loading, useChartTheme, token variables
│   │   │   └── TradeHistoryTable.tsx           # [REFACTOR] StateView, tokenized badges
│   │   ├── backtest/
│   │   │   ├── BacktestForm.tsx                # [REFACTOR] Tokenized ComboboxSelect, no inline RGBA
│   │   │   ├── BacktestHistoryList.tsx         # [REFACTOR] Skeleton pulse, tokenized badge colors
│   │   │   └── results/
│   │   │       ├── StandardResults.tsx         # [REFACTOR] Tokenized KPI cards, Card slots
│   │   │       ├── OptimizerResults.tsx        # [REFACTOR] Replace #161b22 box with Modal primitive
│   │   │       └── ComparisonResults.tsx       # [REFACTOR] useChartTheme hook, tokenized metrics
│   │   ├── modals/
│   │   │   ├── BalanceModal.tsx                # [REFACTOR] react-hook-form + zod, Radix Tabs, sonner toast
│   │   │   ├── TradeModal.tsx                  # [REFACTOR] react-hook-form + zod, Radix Tabs, sonner toast
│   │   │   ├── UpgradeModal.tsx                # [REFACTOR] Tokenized plan cards, semantic text colors
│   │   │   ├── BistDetailModal.tsx             # [REFACTOR] Declarative useBistDetail query, StateView
│   │   │   ├── FundDetailModal.tsx             # [REFACTOR] Declarative useFundDetail query, StateView
│   │   │   ├── IpoDetailModal.tsx              # [REFACTOR] Tokenized status badges, no inline style glows
│   │   │   ├── CurrencyDetailModal.tsx         # [REFACTOR] Tokenized CURRENCY_INFO, no inline styles
│   │   │   ├── KapDetailModal.tsx              # [REFACTOR] Tokenized surfaces, raw disclosure error state
│   │   │   ├── SignalDetailModal.tsx           # [REFACTOR] Tokenized glows, Lucide icons
│   │   │   └── SyncModal.tsx                   # [REFACTOR] Radix Tabs, tokenized inputs
│   │   ├── strategies/
│   │   │   ├── KillSwitchControl.tsx           # [REFACTOR] Semantic status tokens, Button primitive
│   │   │   ├── ShadowTelemetryView.tsx         # [REFACTOR] StateView, semantic status tokens
│   │   │   └── StrategyProfileList.tsx         # [REFACTOR] StateView, Button primitive, semantic tokens
│   │   └── layout/
│   │       ├── Header.tsx                      # [REFACTOR] Tokenized tier badges, tokenized drop shadows
│   │       └── Layout.tsx                      # [REFACTOR] Skip link styling, tokenized layout
│   └── pages/
│       ├── Dashboard.tsx                       # [REFACTOR] Pass query states (isLoading, isError, refetch) to widgets
│       ├── Backtest.tsx                        # [REFACTOR] Radix Tabs, tokenized states
│       ├── Strategies.tsx                      # [REFACTOR] Tokenized layout, query state propagation
│       ├── Login.tsx                           # [REFACTOR] Tokenized surfaces, semantic error alerts
│       ├── Register.tsx                        # [REFACTOR] Tokenized surfaces, semantic strength meter
│       └── NotFound.tsx                        # [REFACTOR] font-heading token, Button primitive
```

---

## 3. Interface Definitions & Token System Contracts

### 3.1. Complete Tailwind CSS v4 `@theme` Specification (`src/index.css`)

```css
@import 'tailwindcss';

@theme {
  /* Brand & Core Accents */
  --color-primary: #2563eb;
  --color-primary-hover: #1d4ed8;
  --color-primary-active: #1e40af;
  --color-primary-muted: rgba(37, 99, 235, 0.15);
  --color-primary-subtle: rgba(37, 99, 235, 0.08);

  --color-accent-purple: #9333ea;
  --color-accent-purple-hover: #7e22ce;
  --color-accent-purple-muted: rgba(147, 51, 234, 0.15);

  --color-accent-neon: #2dd4bf;
  --color-accent-neon-muted: rgba(45, 212, 191, 0.15);

  --color-accent-gold: #f59e0b;
  --color-accent-gold-muted: rgba(245, 158, 11, 0.15);

  /* Semantic Feedback & Status */
  --color-success: #10b981;
  --color-success-hover: #059669;
  --color-success-muted: rgba(16, 185, 129, 0.15);
  --color-success-subtle: rgba(16, 185, 129, 0.08);
  --color-success-border: rgba(16, 185, 129, 0.3);

  --color-danger: #ef4444;
  --color-danger-hover: #dc2626;
  --color-danger-muted: rgba(239, 68, 68, 0.15);
  --color-danger-subtle: rgba(239, 68, 68, 0.08);
  --color-danger-border: rgba(239, 68, 68, 0.3);

  --color-warning: #f59e0b;
  --color-warning-hover: #d97706;
  --color-warning-muted: rgba(245, 158, 11, 0.15);
  --color-warning-subtle: rgba(245, 158, 11, 0.08);
  --color-warning-border: rgba(245, 158, 11, 0.3);

  --color-info: #3b82f6;
  --color-info-muted: rgba(59, 130, 246, 0.15);
  --color-info-border: rgba(59, 130, 246, 0.3);

  /* Surfaces & Backgrounds */
  --color-bg-app: #0a0e17;
  --color-bg-subtle: #0d131f;

  --color-surface-card: rgba(17, 24, 39, 0.4);
  --color-surface-card-hover: rgba(31, 41, 55, 0.6);
  --color-surface-elevated: #111827;
  --color-surface-overlay: rgba(0, 0, 0, 0.7);

  --color-surface-subtle: rgba(255, 255, 255, 0.02);
  --color-surface-subtle-hover: rgba(255, 255, 255, 0.05);
  --color-surface-input: rgba(0, 0, 0, 0.35);
  --color-surface-input-hover: rgba(0, 0, 0, 0.5);

  /* Borders & Dividers */
  --color-border-card: rgba(255, 255, 255, 0.08);
  --color-border-card-hover: rgba(255, 255, 255, 0.15);
  --color-border-subtle: rgba(255, 255, 255, 0.05);
  --color-border-subtle-hover: rgba(255, 255, 255, 0.1);
  --color-border-focus: #2563eb;

  /* Typography */
  --color-text-main: #f8fafc;
  --color-text-secondary: #cbd5e1;
  --color-text-muted: #8896ab;
  --color-text-inverse: #0a0e17;

  /* Chart Colors */
  --color-chart-text: #cbd5e1;
  --color-chart-grid: rgba(255, 255, 255, 0.05);
  --color-chart-grid-subtle: rgba(255, 255, 255, 0.03);
  --color-chart-primary: #2563eb;
  --color-chart-primary-fill: rgba(37, 99, 235, 0.2);
  --color-chart-purple: #9333ea;
  --color-chart-purple-fill: rgba(147, 51, 234, 0.2);
  --color-chart-danger: #ef4444;
  --color-chart-danger-fill: rgba(239, 68, 68, 0.2);
  --color-chart-success: #10b981;
  --color-chart-success-fill: rgba(16, 185, 129, 0.2);

  /* Typography Hierarchy */
  --font-heading: 'Outfit', sans-serif;
  --font-main: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, monospace;

  --text-2xs: 0.625rem;
  --text-2xs--line-height: 0.875rem;

  --text-xs: 0.75rem;
  --text-xs--line-height: 1rem;

  --text-sm: 0.875rem;
  --text-sm--line-height: 1.25rem;

  --text-base: 1rem;
  --text-base--line-height: 1.5rem;

  --text-lg: 1.125rem;
  --text-lg--line-height: 1.75rem;

  --text-xl: 1.25rem;
  --text-xl--line-height: 1.75rem;

  --text-2xl: 1.5rem;
  --text-2xl--line-height: 2rem;

  --text-3xl: 1.875rem;
  --text-3xl--line-height: 2.25rem;

  /* Shadows & Glows */
  --shadow-card: 0 8px 30px rgba(0, 0, 0, 0.12);
  --shadow-card-hover: 0 8px 30px rgba(37, 99, 235, 0.1);
  --shadow-glow-primary: 0 0 20px rgba(37, 99, 235, 0.3);
  --shadow-glow-success: 0 0 20px rgba(16, 185, 129, 0.3);
  --shadow-glow-danger: 0 0 20px rgba(239, 68, 68, 0.3);
  --shadow-glow-warning: 0 0 20px rgba(245, 158, 11, 0.3);
  --shadow-modal: 0 25px 50px -12px rgba(0, 0, 0, 0.7);

  /* Radii */
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
  --radius-xl: 1rem;
  --radius-2xl: 1.25rem;
  --radius-full: 9999px;

  /* Z-Index */
  --z-dropdown: 40;
  --z-sticky: 50;
  --z-modal-backdrop: 90;
  --z-modal: 100;
  --z-toast: 110;
  --z-tooltip: 120;
}
```

---

### 3.2. TypeScript Component Interfaces

#### 1. Composite Card (`components/ui/Card.tsx`)
```tsx
export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}

export interface CardHeaderProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
}

export interface CardTitleProps extends React.HTMLAttributes<HTMLHeadingElement> {
  children: React.ReactNode;
  className?: string;
}

export interface CardDescriptionProps extends React.HTMLAttributes<HTMLParagraphElement> {
  children: React.ReactNode;
  className?: string;
}

export interface CardContentProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
}

export interface CardFooterProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
}

export interface CardValueProps {
  children: React.ReactNode;
  subtitle?: string;
  className?: string;
  subtitleColor?: string;
}
```

#### 2. Accessible Radix Modal (`components/ui/Modal.tsx`)
```tsx
export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  maxWidth?: 'max-w-sm' | 'max-w-md' | 'max-w-lg' | 'max-w-xl' | 'max-w-2xl' | 'max-w-4xl';
  footerAction?: React.ReactNode;
}
```

#### 3. Radix Tabs Wrapper (`components/ui/Tabs.tsx`)
```tsx
export interface TabItem {
  id: string;
  label: string;
  count?: number;
  icon?: React.ReactNode;
}

export interface TabsProps {
  value: string;
  onValueChange: (value: string) => void;
  tabs: TabItem[];
  children?: React.ReactNode;
  className?: string;
  ariaLabel: string;
}
```

#### 4. Semantic Status Badge (`components/ui/Badge.tsx`)
```tsx
export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'primary' | 'success' | 'danger' | 'warning' | 'info' | 'purple' | 'neon' | 'neutral';
  size?: 'sm' | 'md';
  children: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
}
```

#### 5. Universal State Orchestrator (`components/ui/StateView.tsx`)
```tsx
export interface StateViewProps {
  isLoading?: boolean;
  loadingSkeleton?: React.ReactNode;
  isError?: boolean;
  error?: Error | string | null;
  onRetry?: () => void;
  isEmpty?: boolean;
  emptyTitle?: string;
  emptyMessage?: string;
  emptyIcon?: React.ReactNode;
  emptyAction?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}
```

#### 6. Reactive Canvas Theme Hook (`hooks/useChartTheme.ts`)
```tsx
export interface ChartThemeColors {
  textColor: string;
  gridColor: string;
  gridColorSubtle: string;
  primary: string;
  primaryFill: string;
  success: string;
  successFill: string;
  danger: string;
  dangerFill: string;
  purple: string;
  purpleFill: string;
}

export function useChartTheme(): ChartThemeColors;
```

---

## 4. Test Seams and Acceptance Criteria

### 4.1. Unit & Component Test Specifications (`vitest`)

| Test File | Test Cases & Acceptance Criteria |
| :--- | :--- |
| **`Button.test.tsx`** | - Renders all variants (`primary`, `secondary`, `success`, `danger`, `warning`, `ghost`) with semantic token classes.<br>- Renders `<span data-testid="loading-spinner">` when `isLoading=true` and disables click events.<br>- Passes `expect(await axe(container)).toHaveNoViolations()`. |
| **`Card.test.tsx`** | - Renders slot composition (`Card`, `CardHeader`, `CardTitle`, `CardContent`, `CardValue`, `CardFooter`).<br>- Respects motion reduction preferences.<br>- Passes `axe` accessibility test. |
| **`Modal.test.tsx`** | - Mounts `@radix-ui/react-dialog` inside portal.<br>- Renders both `<Dialog.Title>` and accessible `<Dialog.Description>`.<br>- Traps focus and closes on `Esc` key or close button click.<br>- Passes `axe` accessibility test. |
| **`Tabs.test.tsx`** | - Renders `@radix-ui/react-tabs` with keyboard arrow key navigation.<br>- Emits `onValueChange` on tab activation.<br>- Passes `axe` accessibility test. |
| **`StateView.test.tsx`** | - Renders `loadingSkeleton` when `isLoading=true`.<br>- Renders actionable dark error card with retry button when `isError=true`.<br>- Renders empty icon and placeholder when `isEmpty=true`.<br>- Renders `children` when data is loaded successfully. |
| **`useChartTheme.test.ts`**| - Reads `--color-chart-text`, `--color-primary`, etc. from computed document styles.<br>- Returns valid hex/rgba strings for canvas rendering. |

### 4.2. Acceptance Criteria Checklist

- [ ] **Zero Inline RGBA/Hex Styles**: No hardcoded `#...` or `rgba(...)` strings in JSX files outside canvas initialization.
- [ ] **Zero Raw CSS Variable Literals**: No `bg-[var(--color-...)]` or `text-[var(--color-...)]` in class strings.
- [ ] **Standardized Typographic Scale**: All text classes conform to `text-2xs`, `text-xs`, `text-sm`, `text-base`, `text-lg`, `text-xl`, `text-2xl`, `text-3xl`, and headings use `font-heading`.
- [ ] **100% 4-State Lifecycle Coverage**: All 6 dashboard widgets and 3 backtest result views handle Loading, Error, Empty, and Data states explicitly.
- [ ] **100% Form Schema Validation**: `BalanceModal`, `TradeModal`, `BacktestForm`, `SyncModal`, `Login`, and `Register` validate with `zod` and notify on error via `sonner`.
- [ ] **WCAG 2.1 AA Accessibility**: All component tests pass automated `axe` checks and `npm run validate` passes with 0 errors.

---

## 5. Migration Plan

```mermaid
timeline
    title UI Token & Primitive Migration Roadmap
    section Phase 1 : Design Tokens & Primitives
      Update src/index.css @theme tokens : P0
      Build & test Button, Card, Modal, Tabs, Badge : P0
      Build StateView & useChartTheme : P0
      Run npm run validate & axe checks : P0
    section Phase 2 : Widgets & Modals Migration
      Refactor Dashboard Widgets (Holdings, Signals, Market, Portfolio) : P1
      Refactor Detail Modals (BIST, Fund, IPO, Currency, KAP) : P1
      Refactor Backtest Form, History, & Results (Standard, Opt, Comp) : P1
      Refactor Strategies Screen & Strategy Registry : P1
      Refactor Auth Pages (Login, Register) & Layout : P1
      Full E2E Playwright validation : P1
```

### Phase 1: Core Foundation & Atomic Primitives
1. Update `src/index.css` `@theme` with complete token palette.
2. Build and unit test `Button.tsx`, composite `Card.tsx`, `Modal.tsx`, `Tabs.tsx`, `Badge.tsx`, `Skeleton.tsx`, and `StateView.tsx`.
3. Create `src/lib/chartTheme.ts` and `src/hooks/useChartTheme.ts`.
4. Run `npm run validate` to ensure 0 lint, typecheck, or test failures.

### Phase 2: Domain Widgets, Modals & Views
1. Refactor `components/dashboard/` to wrap data grids in `<StateView />` and bind queries.
2. Refactor `components/modals/` to consume declarative queries (`useBistDetail`, `useFundDetail`), Radix Tabs, and `zod` form schemas.
3. Refactor `components/backtest/` (`BacktestForm`, `BacktestHistoryList`, `StandardResults`, `OptimizerResults`, `ComparisonResults`).
4. Refactor `components/strategies/` and `pages/` (`Dashboard.tsx`, `Backtest.tsx`, `Strategies.tsx`, `Login.tsx`, `Register.tsx`, `NotFound.tsx`).
5. Execute `npm run validate:full` (TypeCheck + Lint + Unit Coverage + E2E Playwright).

---

## 6. Dependency Analysis

| Dependency | Purpose | Impact & Compatibility |
| :--- | :--- | :--- |
| `tailwindcss` (v4.3.3) | CSS Engine & Theme Variables | Fully compatible; theme tokens configured via `@theme` in `src/index.css`. |
| `@radix-ui/react-dialog` (v1.1.23) | Headless Accessible Modal | Already installed in `package.json`; modal refactor ensures 100% a11y compliance. |
| `@radix-ui/react-tabs` (v1.1.21) | Headless Tabbed Navigation | Already installed in `package.json`; replaces custom button bars. |
| `react-select` (v5.10.2) | Async multi-asset select in Backtest | Retained via `<Select />` wrapper with CSS custom properties injection. |
| `lightweight-charts` (v5.2.0) | TradingView financial charts | Synchronized via `useChartTheme()` hook. |
| `chart.js` (v4.5.1) & `react-chartjs-2` | Performance line & doughnut charts | Synchronized via `useChartTheme()` hook. |
| `sonner` (v2.0.7) | Toast notifications | Unified toast notifications on form mutation errors. |
| `framer-motion` (v13.0.0) | Accessible micro-animations | Standardized `useReducedMotion()` fallbacks across cards and buttons. |

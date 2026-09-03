# ADR 0015: Design Token Invariance, 4-State Component Contracts & Radix UI Alignment

**Status:** Accepted  
**Date:** 2026-09-03  
**Deciders:** AI Pair Programmer, Medici Frontend & Quantitative Architecture Team  
**Consulted:** PRD-2026-006, CONVENTIONS.md, CONTEXT.md, ADR 0011, ADR 0014  

---

## 1. Context

A comprehensive frontend architectural audit of `src/dashboard-client/src/` revealed significant deviations from production UI standards:
1. **Hardcoded Styling & Theme Bypasses**: Over 120+ raw hex/rgb color strings, 20+ inline `style={{ ... }}` blocks (including 65+ lines of inline styles inside `BacktestForm.tsx`), and 90+ instances of raw CSS variable syntax (`bg-[var(--color-primary)]`) bypassing Tailwind v4 `@theme` utility tokens.
2. **Typography Inconsistencies**: Font families were split between `font-['Outfit']` string literals and `font-heading`, alongside arbitrary font sizes (`text-[8px]`, `text-[10px]`, `text-[13px]`) and mismatched tracking across widgets.
3. **State Lifecycle Gaps**: 18 component surfaces lacked explicit 4-state lifecycle handling (**Loading**, **Error**, **Empty**, **Data**). Critical widgets (`HoldingsTable`, `ActiveSignals`, `MarketOverview`, `PortfolioOverview`) had no error handling for failed API queries, while `TradingChart` and `UnderwaterChart` rendered unstyled light-theme error boxes.
4. **Radix Primitive Misalignment**: Modals lacked required accessibility descriptors (`<Dialog.Description>`), custom button bars were hand-rolled instead of utilizing `@radix-ui/react-tabs`, and `OptimizerResults` rendered an unportalized custom modal container (`#161b22`).

---

## 2. Decisions

We adopt the following institutional design system and component architecture standards:

### 2.1. Design Token Invariance & Tailwind CSS v4 Theme Tokenization
- All styling must resolve strictly through semantic tokens defined in `src/index.css` `@theme`.
- **Zero-Tolerance Rules**:
  - Arbitrary bracket classes (`bg-[#...]`, `text-[10px]`, `p-[13px]`) and raw CSS variable literals (`bg-[var(--color-...)]`) are prohibited in favor of semantic utilities (`bg-surface-card`, `text-text-main`, `border-border-card`, `bg-primary`, `text-success`).
  - Inline `style={{ ... }}` is strictly prohibited except for dynamic canvas/chart pixel calculations.
- Comprehensive token scales established:
  - **Surfaces**: `bg-bg-app`, `bg-surface-card`, `bg-surface-elevated`, `bg-surface-subtle`, `bg-surface-input`.
  - **Borders**: `border-border-card`, `border-border-subtle`, `border-border-focus`.
  - **Typography**: `font-heading`, `font-main`, `font-mono`, scale `text-2xs` (10px) through `text-3xl` (30px).
  - **Feedback & Badges**: `bg-success`, `bg-danger`, `bg-warning`, `bg-info` (+ `*-muted`, `*-border`, `*-subtle`).
  - **Elevations**: `shadow-card`, `shadow-card-hover`, `shadow-modal`, `shadow-glow-{variant}`.

### 2.2. Slot-Based Component Composition
- Refactor monolithic primitives into composable slot-based components (`Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`, `CardFooter`, `CardValue`) rather than monolithic prop bags.

### 2.3. 4-State Component Lifecycle Contract
- Every data-consuming component must strictly handle all 4 states:
  1. **Loading**: Pulse `<Skeleton />` components mirroring target layout dimensions.
  2. **Error**: Dark-themed actionable error state with error description and an optional retry callback (`onRetry`).
  3. **Empty**: Centered icon placeholder with guidance and contextual call-to-action button.
  4. **Data**: Rendered data table/chart layout.
- Introduce `StateView` primitive to standardize 4-state orchestration across widgets.

### 2.4. Radix UI Headless Primitive Alignment
- **Modals / Dialogs**: Ensure 100% compliance with `@radix-ui/react-dialog` by including `<Dialog.Title>` and `<Dialog.Description>` (or `aria-describedby={undefined}`), Lucide `X` icon, and portal overlays.
- **Tabs**: Standardize on `@radix-ui/react-tabs` across `MarketOverview`, `SyncModal`, `Backtest`, `BalanceModal`, and `TradeModal`.
- **Combobox / Select**: Standardize `react-select` integration in `BacktestForm` by injecting tokenized CSS variables, eliminating raw RGBA inline objects.

### 2.5. Per-Widget Fault Domain & Error Resilience
- Domain widgets must isolate network and query failures locally using `StateView`.
- A 500 error on `useSignals()` or `useKap()` will render an isolated widget error banner with a 1-click `refetch()` button, keeping the remaining dashboard widgets fully operational.
- Global `<ErrorBoundary />` is reserved strictly for unhandled JavaScript runtime exceptions.

### 2.6. Centralized Canvas Theme Synchronization (`useChartTheme`)
- Canvas rendering engines (`Lightweight Charts`, `Chart.js`) must receive colors exclusively via a centralized, typed `useChartTheme()` hook.
- Eliminates all hardcoded `#3B82F6` and `rgba(...)` fallback strings, ensuring automatic synchronization with Tailwind CSS `@theme` variables.

### 2.7. Automated WCAG 2.1 AA Accessibility Testing Gate
- All atomic primitives and interactive widgets must pass automated `axe-core` accessibility assertions (`expect(await axe(container)).toHaveNoViolations()`) in unit tests.
- Enforces `aria-busy="true"` on loading skeletons and screen-reader accessible names across all buttons, inputs, and tables.

### 2.8. Declarative Modal Data Hydration
- Replace all imperative `useEffect` data fetching in modals (`BistDetailModal`, `FundDetailModal`) with declarative TanStack Query hooks (`useBistDetail`, `useFundDetail`).
- Apply `staleTime: 5 * 60 * 1000` (5 min) and `enabled: Boolean(isOpen && entityId)` to eliminate redundant network fetches and handle loading/error transitions natively.

### 2.9. 100% Form Schema Validation & Mobile Ergonomics
- Standardize all interactive forms (`BalanceModal`, `TradeModal`, `BacktestForm`, `SyncModal`, `Login`, `Register`) onto `react-hook-form` + `zod` resolvers.
- Discontinue silent `console.error` logs; surface mutation errors via `sonner` toasts and inline field alert banners.
- Enforce `max-h-[90dvh]` modal constraints with fixed headers, scrollable bodies (`overflow-y-auto overscroll-contain`), and sticky action footers ensuring CTAs remain accessible on mobile viewports.

### 2.10. Two-Phase Phased Rollout
- **Phase 1**: Upgrade token foundation (`src/index.css`), atomic primitives (`Button`, `Card`, `Modal`, `Tabs`, `Badge`, `Skeleton`, `StateView`), and canvas theme hook (`useChartTheme`).
- **Phase 2**: Systematically refactor domain widgets, backtest forms, detail modals, and pages.

---

## 3. Consequences

### Positive
- **Visual Consistency & Predictability**: Eliminates color drift, font mismatches, and jarring layout shifts across dark-mode widgets.
- **Error Resilience**: Failed backend queries or network drops present clear, actionable recovery prompts with 1-click retry instead of frozen or broken layouts.
- **Accessibility Compliance (WCAG 2.1 AA)**: Accessible focus rings, reduced-motion fallbacks, keyboard navigation, and Radix screen-reader descriptors.
- **Maintainability & Speed**: Modifying a theme token instantly cascades across all charts, widgets, and modals without hunting for scattered hex values.

### Negative / Trade-offs
- Refactoring requires touching ~25 files across `src/dashboard-client/src/`.
- Pre-existing tests checking specific hardcoded classnames (e.g. `font-['Outfit']`) must be updated to assert semantic token classes.

# Engineering Specification: Frontend Modernization, Type Safety & Agentic Tooling

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0001](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0001-fastapi-backend-architecture.md), [ADR 0005](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0005-react-frontend-architecture.md)  
**Date**: 2026-08-31  

---

## 1. Technical Problem Statement

The Medici frontend client (`src/dashboard-client`) is built on modern frameworks (React 19, Vite, Tailwind CSS v4, Zustand, TanStack Query), but suffers from critical architectural and developer-discipline gaps that degrade AI-agent pair-programming reliability and human code maintainability:

1. **Zero Type Safety (100% `.jsx` Codebase):** All 22+ components, hooks, stores, and API clients lack TypeScript type definitions. AI agents frequently hallucinate prop types, pass misaligned arguments, and cannot detect breaking API changes at build-time.
2. **Near-Zero Automated Test Coverage:** Only 2 component test files exist (`Card.test.jsx`, `BacktestHistoryList.test.jsx`), covering <10% of UI primitives. Changes to core components (e.g. `Button`, `Modal`, `HoldingsTable`) risk regressions without automated detection.
3. **Unconfigured E2E Infrastructure:** `@playwright/test` is installed in `devDependencies`, but lacks `playwright.config.ts`, test suites, and mock fixtures. Critical workflows (Authentication, KPI rendering, Trade modal execution) have zero end-to-end regression protection.
4. **Toolchain & Quality Gate Deficit:** Missing Prettier formatting, missing `tsconfig.json`, missing `npm run validate` composite gate script, and design tokens are applied via ad-hoc `bg-[var(--color-primary)]` inline strings rather than standardized Tailwind v4 semantic utility classes.
5. **No Isolated Component Development (Storybook):** Components cannot be verified or styled in isolation from the full application and running FastAPI backend.

---

## 2. Proposed Architecture Changes

```
src/dashboard-client/
├── CONVENTIONS.md                     # [NEW] Canonical frontend rules and agent prompt instructions
├── tsconfig.json                      # [NEW] Strict TS compiler configuration (allowJs: true)
├── tsconfig.node.json                 # [NEW] Vite & node script TS configuration
├── .prettierrc                        # [NEW] Prettier formatting rules
├── .editorconfig                      # [NEW] Editor consistency rules
├── playwright.config.ts               # [NEW] Playwright E2E configuration
├── .storybook/                        # [NEW] Storybook 8 configuration
│   ├── main.ts
│   └── preview.ts
├── e2e/                               # [NEW] End-to-end test suites
│   ├── fixtures/
│   │   └── mock-api.ts                # page.route() mock handlers for Auth, Dashboard, Backtest
│   ├── auth.spec.ts                   # Login, register, token refresh, and redirect tests
│   └── dashboard.spec.ts              # KPI cards, charts, tabs, and trade modal tests
└── src/
    ├── types/                         # [NEW] Strict TypeScript domain contracts & Zod schemas
    │   ├── auth.ts
    │   ├── portfolio.ts
    │   ├── signals.ts
    │   ├── market.ts
    │   └── backtest.ts
    ├── stores/                        # [MIGRATE -> .ts] Zustand global state stores
    │   ├── useAuthStore.ts
    │   └── useModalStore.ts
    ├── hooks/                         # [MIGRATE -> .ts] TanStack Query & lifecycle hooks
    │   ├── useAuth.ts
    │   ├── useDashboardData.ts
    │   ├── useBacktest.ts
    │   ├── usePriceHistoryStats.ts
    │   └── useSync.ts
    ├── components/
    │   ├── ui/                        # [MIGRATE -> .tsx] Atomic UI primitives with tests & stories
    │   │   ├── Button/
    │   │   │   ├── Button.tsx
    │   │   │   ├── Button.test.tsx
    │   │   │   └── Button.stories.tsx
    │   │   ├── Card/
    │   │   ├── Modal/
    │   │   ├── Skeleton/
    │   │   ├── ErrorBoundary/
    │   │   └── ReturnStats/
    │   ├── dashboard/                 # [MIGRATE -> .tsx] Composed dashboard widgets
    │   │   ├── PortfolioOverview.tsx
    │   │   ├── ActiveSignals.tsx
    │   │   ├── HoldingsTable.tsx
    │   │   ├── MarketOverview.tsx
    │   │   └── TradeHistoryTable.tsx
    │   └── backtest/                  # [MIGRATE -> .tsx] Backtest widgets & charts
    └── pages/                         # [MIGRATE -> .tsx] Route-level views
        ├── Dashboard.tsx
        ├── Backtest.tsx
        ├── Login.tsx
        ├── Register.tsx
        └── NotFound.tsx
```

---

## 3. Interface & Contract Definitions

### 3.1 Domain Contracts & Zod Schemas (`src/types/`)

#### Portfolio Contracts (`src/types/portfolio.ts`)
```typescript
import { z } from 'zod';

export const HoldingItemSchema = z.object({
  asset_code: z.string(),
  asset_type: z.string(),
  quantity: z.string(),
  cost_basis: z.string(),
  current_price: z.string(),
  current_value: z.string(),
  pnl: z.string(),
  pnl_pct: z.number(),
  weight: z.number(),
  net_pnl: z.string().default("0"),
  net_pnl_pct: z.number().default(0.0),
  buy_valor_days: z.number().default(0),
  sell_valor_days: z.number().default(0),
  stopaj_rate: z.number().default(0.0),
});

export type HoldingItem = z.infer<typeof HoldingItemSchema>;

export const PortfolioResponseSchema = z.object({
  total_value: z.string(),
  total_cost: z.string(),
  total_return: z.string(),
  total_return_pct: z.number(),
  holdings: z.array(HoldingItemSchema),
  allocation: z.record(z.string(), z.number()),
  cash_balance: z.string().default("0"),
  pending_cash: z.string().default("0"),
  pending_settlements: z.array(z.record(z.string(), z.any())).default([]),
});

export type PortfolioData = z.infer<typeof PortfolioResponseSchema>;
```

#### Signal Contracts (`src/types/signals.ts`)
```typescript
import { z } from 'zod';

export const SignalSchema = z.object({
  id: z.string(),
  signal_type: z.string(),
  asset_code: z.string(),
  action: z.enum(['BUY', 'SELL', 'HOLD']),
  confidence: z.number().min(0).max(100),
  message: z.string(),
  created_at: z.string(),
  is_active: z.boolean(),
  details: z.record(z.string(), z.any()).nullable().optional(),
});

export type Signal = z.infer<typeof SignalSchema>;
```

#### Trade Submission Contract (`src/types/trades.ts`)
```typescript
import { z } from 'zod';

export const TradeRequestSchema = z.object({
  asset_code: z.string().min(1).max(20).regex(/^[A-Za-z0-9_]+$/),
  asset_type: z.string().min(1).max(20),
  action: z.enum(['BUY', 'SELL']),
  quantity: z.string().refine((val) => Number(val) > 0, "Miktar 0'dan büyük olmalıdır"),
  price: z.string().refine((val) => Number(val) > 0, "Fiyat 0'dan büyük olmalıdır"),
  notes: z.string().max(500).default(''),
  timestamp: z.string().optional(),
});

export type TradeRequest = z.infer<typeof TradeRequestSchema>;
```

### 3.2 Typed UI Component Contract Standard (`src/components/ui/Button.tsx`)
```typescript
import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { cn } from '../../lib/utils';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  /** Visual appearance variant */
  variant?: 'primary' | 'secondary' | 'success' | 'danger' | 'warning' | 'ghost';
  /** Button sizing token */
  size?: 'sm' | 'md' | 'lg';
  /** Displays loading spinner and disables interaction */
  isLoading?: boolean;
  /** Disables Framer Motion micro-hover animation */
  noScale?: boolean;
  children: React.ReactNode;
}

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  isLoading = false,
  noScale = false,
  disabled = false,
  className = '',
  type = 'button',
  onClick,
  ...props
}: ButtonProps) {
  const shouldReduceMotion = useReducedMotion();
  const isFullWidth = className.includes('w-full') || noScale;

  const baseStyles =
    "inline-flex items-center justify-center font-semibold rounded-md transition-all duration-150 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-primary focus-visible:ring-offset-bg-color";

  const variants = {
    primary: "bg-primary hover:bg-primary-hover text-white shadow-sm",
    secondary: "bg-white/5 hover:bg-white/10 text-white border border-white/10 backdrop-blur-sm",
    success: "bg-success hover:bg-emerald-600 text-white shadow-sm",
    danger: "bg-danger hover:bg-red-600 text-white shadow-sm",
    warning: "bg-warning hover:bg-amber-600 text-white shadow-sm",
    ghost: "bg-transparent hover:bg-white/5 text-text-muted hover:text-white",
  };

  const sizes = {
    sm: "px-3 py-1.5 text-xs min-h-[44px] min-w-[44px] sm:min-h-0 sm:min-w-0",
    md: "px-4 py-2 text-sm",
    lg: "px-6 py-3 text-base",
  };

  return (
    <motion.button
      whileHover={!disabled && !isLoading && !shouldReduceMotion && !isFullWidth ? { scale: 1.02 } : {}}
      whileTap={!disabled && !isLoading && !shouldReduceMotion ? { scale: 0.98 } : {}}
      type={type}
      className={cn(baseStyles, variants[variant], sizes[size], className)}
      onClick={onClick}
      disabled={disabled || isLoading}
      aria-busy={isLoading}
      {...props}
    >
      {isLoading && (
        <span className="mr-2 inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
      )}
      {children}
    </motion.button>
  );
}
```

---

## 4. Test Seams & Acceptance Criteria

### 4.1 Unit & Component Tests (Vitest + Testing Library)
- **UI Primitives (`src/components/ui/`)**:
  - `Button`: Verify variant styles, loading state spinner, disabled click suppression, and `min-h-[44px]` touch target assertion.
  - `Card`: Verify header, description, title, and children slot rendering.
  - `Modal`: Verify Radix Dialog open/close lifecycle, keyboard escape dismissal, and trap-focus containment.
  - `Skeleton`: Verify animate-pulse classes and custom dimensions.
  - `ErrorBoundary`: Verify error capture fallback rendering and retry button invocation.
- **Composed Feature Components (`src/components/dashboard/`)**:
  - Mock hooks directly via `vi.mock('../../hooks/useDashboardData')`.
  - Assert 4 mandatory UI states:
    1. `isLoading: true` -> Skeleton placeholder renders.
    2. `isError: true` -> Error notification with retry trigger.
    3. `data: []` -> Clean empty state badge.
    4. `data: [...]` -> Fully populated data table and KPI cards.

### 4.2 End-to-End Tests (Playwright with `page.route()`)
- **`e2e/auth.spec.ts`**:
  - Unauthenticated user navigating to `/` is redirected to `/login`.
  - Submitting `/login` triggers mock POST `/api/auth/token` and redirects to `/dashboard`.
  - Submitting invalid credentials shows inline error toast.
- **`e2e/dashboard.spec.ts`**:
  - Intercept `/api/portfolio/summary` and `/api/signals/active`.
  - Verify total portfolio value, daily P&L badge color (green for positive, red for negative).
  - Open Trade Modal, fill form with Zod validation, and assert POST `/api/portfolio/trade` payload format.

### 4.3 Composite Validation Checkpoint (`npm run validate`)
Executing `npm run validate` inside `src/dashboard-client` must pass with zero warnings/errors:
1. `tsc --noEmit` -> 0 type errors.
2. `oxlint` -> 0 lint rule violations.
3. `prettier --check src/` -> 0 formatting diffs.
4. `vitest run` -> 100% test pass rate.
5. `vite build` -> Output bundle successfully generated in `dist/`.

---

## 5. Migration & Phased Rollout Plan

```
Phase 1: Foundation & Type Safety
  ├── Task 1.1: Create src/dashboard-client/CONVENTIONS.md
  ├── Task 1.2: Install typescript, @types/* and configure tsconfig.json (allowJs: true)
  ├── Task 1.3: Create src/types/ (portfolio, signals, market, backtest, auth)
  ├── Task 1.4: Migrate stores/ and hooks/ to .ts
  └── Task 1.5: Migrate and write unit tests for components/ui/ primitives (Button, Card, Modal, etc.)

Phase 2: Tooling, Formatter & E2E Safety Gate
  ├── Task 2.1: Add Prettier config (.prettierrc) & npm scripts (format, typecheck, test:coverage)
  ├── Task 2.2: Add unified "validate" script
  ├── Task 2.3: Initialize playwright.config.ts with mock helper fixtures
  └── Task 2.4: Implement e2e/auth.spec.ts and e2e/dashboard.spec.ts suites

Phase 3: Composed Widgets, Pages & Storybook
  ├── Task 3.1: Migrate composed components (HoldingsTable, ActiveSignals, MarketOverview, etc.) to .tsx
  ├── Task 3.2: Migrate top-level pages (Dashboard, Backtest, Login, Register) to .tsx
  ├── Task 3.3: Install & configure Storybook 8 (@storybook/react-vite) with stories for ui/ primitives
  └── Task 3.4: Refactor Tailwind classes to native @theme semantic tokens (bg-primary, border-card-border)

Phase 4: Visual Regression & Polish
  ├── Task 4.1: Add Playwright visual snapshot tests (toHaveScreenshot)
  ├── Task 4.2: Integrate @axe-core/playwright and jest-axe accessibility checks
  └── Task 4.3: Set test coverage thresholds (>70% on UI primitives and hooks)
```

---

## 6. Dependency Analysis

### New Dependencies to Install (`src/dashboard-client`)
```json
{
  "devDependencies": {
    "typescript": "^5.7.0",
    "prettier": "^3.5.0",
    "@storybook/react": "^8.6.0",
    "@storybook/react-vite": "^8.6.0",
    "@storybook/addon-essentials": "^8.6.0",
    "@storybook/addon-interactions": "^8.6.0",
    "@storybook/addon-a11y": "^8.6.0",
    "@storybook/test": "^8.6.0",
    "storybook": "^8.6.0",
    "@axe-core/playwright": "^4.10.0",
    "jest-axe": "^9.0.0",
    "@vitest/coverage-v8": "^3.0.0"
  }
}
```

---

## 7. Medici Engineering Standards Alignment
- **Python / Backend Compatibility:** Zero backend code or database migrations required; fully backward-compatible with FastAPI endpoints in `src/dashboard/routes/`.
- **Package Management:** Managed via standard npm in `src/dashboard-client/`.
- **Type Checking:** Strict TypeScript (`strict: true`) aligned with Python's `mypy --strict` policy across the backend.
- **Fail-Closed Architecture:** Unhandled UI exceptions trapped gracefully by `ErrorBoundary.tsx` with error telemetry and user recovery actions.

# Frontend UI Conventions — Medici Dashboard Client

This document defines the frontend development standards and component conventions for `src/dashboard-client`. AI agents and engineers must adhere to these patterns.

---

## 1. Directory Structure

```
src/
├── types/              # Domain TypeScript interfaces and Zod schemas
├── stores/             # Zustand global state stores (use*Store.ts)
├── hooks/              # Custom hooks (TanStack Query hooks, helpers)
├── lib/                # Utility helpers (utils.ts, cn helper)
├── components/
│   ├── ui/             # Atomic, headless, or styled primitives (Button, Card, Modal, etc.)
│   ├── dashboard/      # Composed domain widgets (PortfolioOverview, ActiveSignals, etc.)
│   ├── backtest/       # Backtest domain components & chart visualizers
│   ├── layout/         # Top-level shell layout, Sidebar, Header
│   └── modals/         # Interactive modals (TradeModal, etc.)
├── pages/              # Lazy-loaded route views (Dashboard, Backtest, Login, Register)
└── constants/          # Application-wide constants & navigation menus
```

---

## 2. Component Contract & Architecture

- **Typed Props & JSDoc**: Every component must export an explicit `interface ComponentProps` with JSDoc comments describing props.
- **Composition over Configuration**: Prefer slot-based children composition (`CardHeader`, `CardTitle`, `CardContent`) over massive monolithic prop bags.
- **Explicit States**: Every data-rendering component must explicitly handle 4 states:
  1. **Loading**: Use `<Skeleton />` pulse components matching the target layout (avoid generic fullscreen spinners).
  2. **Error**: Render actionable recovery feedback via `<ErrorBoundary />` or retry prompts.
  3. **Empty**: Clear empty-state placeholder with helpful guidance.
  4. **Data**: Rendered data table / charts.

Example Component Structure:
```tsx
export interface MetricCardProps {
  /** Metric headline title */
  title: string;
  /** Primary formatted numerical value */
  value: string | number;
  /** Optional percentage change */
  changePct?: number;
  /** Loading state indicator */
  isLoading?: boolean;
}

export function MetricCard({ title, value, changePct, isLoading = false }: MetricCardProps) {
  if (isLoading) {
    return <Skeleton className="h-28 w-full rounded-xl" />;
  }
  // render card
}
```

---

## 3. Styling & Design Tokens (Tailwind CSS v4)

- Theme tokens are configured via `@theme` in `src/index.css`.
- **Use Semantic Utility Classes**:
  - Background: `bg-bg-color`, `bg-card-bg`, `bg-card-bg-hover`
  - Text: `text-text-main`, `text-text-secondary`, `text-text-muted`
  - Borders: `border-card-border`, `border-card-border-hover`
  - Accents: `bg-primary`, `bg-primary-hover`, `text-success`, `text-danger`, `text-warning`
- **Avoid raw inline CSS variable syntax** (e.g. use `bg-primary` instead of `bg-[var(--color-primary)]`).
- **Always support `focus-visible` and `prefers-reduced-motion`** for interactive elements.

---

## 4. State Management Taxonomy

1. **UI State** (Modal visibility, active tabs): Local `useState` or lightweight `useModalStore.ts`.
2. **Server State** (Portfolio balance, active signals, backtest results): **TanStack Query** (`useQuery`, `useMutation`).
3. **Global App State** (User identity, auth tokens): **Zustand** (`useAuthStore.ts`).
4. **URL State** (Date filters, strategy parameters): `useSearchParams` via `react-router-dom`.
5. **Form State**: `react-hook-form` + `zod` resolver.

---

## 5. Testing & Quality Gate

- **Unit / Component Tests**: Vitest + React Testing Library (`*.test.tsx`).
- **Hook Mocks**: In feature component tests, mock hooks directly (`vi.mock('../../hooks/useDashboardData')`).
- **E2E Tests**: Playwright (`*.spec.ts`) using `page.route()` mock helpers in `e2e/fixtures/mock-api.ts`.
- **Architectural Boundary Linting**: `dependency-cruiser` (`npm run lint:deps`) strictly enforces:
  - Primitives in `src/components/ui/` cannot import domain widgets, pages, or modals (`no-ui-importing-domains`).
  - State stores in `src/stores/` cannot import React hooks or query pipelines (`no-stores-importing-hooks`).
  - Custom hooks in `src/hooks/` cannot import presentation components (`no-hooks-importing-components`).
  - Circular module dependencies are strictly prohibited across `src/` (`no-circular-dependencies`).
- **Sanity Check**: Always verify changes before committing:
  ```bash
  npm run validate
  ```

---

## 6. Developer Onboarding & Environment Setup

When bootstrapping the frontend client locally or in CI environments:

1. **Copy the Environment Template**:
   ```bash
   cp .env.example .env
   ```

2. **Configuration Variables Reference**:
   | Variable | Default / Example | Purpose |
   |:---|:---|:---|
   | `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | Upstream FastAPI backend server target for Vite dev server (`/api/*` reverse proxy). |
   | `VITE_ENABLE_MOCK_API` | `false` | Set to `true` for offline UI development and demo mode without running the Python backend. |
   | `VITE_SENTRY_DSN` | *(empty in local dev)* | Sentry Error Monitoring & Session Replay DSN. Leave unset/empty to disable. |
   | `VITE_ENV` | `development` | Active runtime environment name (`development`, `staging`, `production`). |
   | `SENTRY_AUTH_TOKEN` | *(optional)* | Build-time Sentry auth token for release sourcemap uploads (`vite.config.js`). |
   | `SENTRY_ORG` | `medici` | Build-time Sentry organization slug for sourcemap releases. |
   | `SENTRY_PROJECT` | `medici-dashboard` | Build-time Sentry project identifier for sourcemap releases. |

3. **Install & Run Dev Server**:
   ```bash
   npm install
   npm run dev
   ```

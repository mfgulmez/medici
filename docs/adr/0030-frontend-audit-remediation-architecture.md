# ADR 0030 — Frontend Audit Remediation Architecture

**Date:** 2026-09-08  
**Status:** Accepted  
**Deciders:** Product Owner + Antigravity AI  
**Source:** Frontend Audit (2026-09-08) — Grill-With-Docs Session  

---

## Context

A comprehensive 14-dimension frontend audit scored the Medici dashboard-client at **76/100**, identifying 2 critical security gaps (localStorage auth tokens, no CSP), zero agentic UI, zero i18n, and no mobile-native app. This ADR records the architectural decisions made during a Socratic stress-test of the remediation plan.

---

## Decisions

### D1: Auth Token Storage → HttpOnly Cookie Sessions

**Decision:** Migrate auth tokens from `localStorage` (in `useAuthStore`) to **HttpOnly, Secure, SameSite=Strict session cookies** managed entirely by the FastAPI backend. The frontend never touches the token.

**Rationale:**
- Industry standard for fintech (BDDK/SPK-regulated Turkish fintech, Bloomberg, Interactive Brokers, Robinhood all use HttpOnly cookies)
- Eliminates XSS token exfiltration vector entirely — JavaScript cannot read HttpOnly cookies
- The existing Double-Submit CSRF pattern (`medici_csrf` cookie + `X-CSRF-Token` header) remains and is strengthened by this change
- `useAuthStore` will be simplified to track only session state (is_authenticated, user profile) without storing tokens

**Consequences:**
- API requests must use `credentials: 'include'` (or axios `withCredentials: true`)
- Backend must set `Set-Cookie` with `HttpOnly; Secure; SameSite=Strict; Path=/`
- Cross-origin deployments require proper CORS + proxy configuration
- React Native mobile app will use `expo-secure-store` for token storage instead (platform-specific adapter)

---

### D2: Content Security Policy → Server-Side Response Header

**Decision:** Implement CSP via **FastAPI middleware response headers**, not `<meta>` tags.

**Rationale:**
- PCI-DSS and OWASP explicitly recommend response headers over `<meta>` tags
- `<meta>` tags cannot enforce `frame-ancestors` (clickjacking protection) or `report-uri`/`report-to` (violation reporting)
- Server-side headers cover all responses including API endpoints, not just HTML pages
- KAP disclosure rendering via `dangerouslySetInnerHTML` + DOMPurify is a known XSS attack surface that CSP provides defense-in-depth for

**Consequences:**
- FastAPI middleware must be created/updated to inject `Content-Security-Policy` header
- CSP directives must allowlist: Vite dev server (dev), TradingView chart CDN (if any), Sentry SDK endpoint
- `report-uri` or `report-to` should point to Sentry CSP reporting endpoint
- Initial deployment should use `Content-Security-Policy-Report-Only` to avoid breaking existing functionality

---

### D3: Error Telemetry → Sentry

**Decision:** Integrate **Sentry** for frontend error monitoring, source map upload, and performance tracing.

**Rationale:**
- Industry standard for frontend error tracking across fintech (used by Stripe, Coinbase, Revolut)
- Source map upload enables readable stack traces from minified production builds
- Session replay feature aids UX debugging for complex financial workflows
- Free tier (5K errors/month) is sufficient for early-stage product
- Breadcrumb tracking captures the sequence of user actions leading to errors

**Consequences:**
- `@sentry/react` added to dependencies (~30KB gzipped)
- Vite build pipeline must upload source maps to Sentry (via `@sentry/vite-plugin`)
- Sentry DSN must be configured as an environment variable
- Error boundaries (`ErrorBoundary.tsx`, `WidgetErrorBoundary.tsx`) should report to Sentry
- CSP must allowlist Sentry ingest endpoint

---

### D4: Bundle Optimization → React Compiler + Manual Chunks + Size Budget

**Decision:** Enable the **React 19 Compiler** for automatic memoization, configure **manual vendor chunks** in Vite, and add **`size-limit` CI budget gates**.

**Rationale:**
- React Compiler (recommended by Meta, Google, Vercel for React 19) eliminates the need for manual `useCallback`/`React.memo` — the compiler auto-infers optimal memoization boundaries
- Manual vendor chunks isolate heavy libraries (`lightweight-charts` ~200KB, `chart.js`, `framer-motion`) into separate cacheable chunks
- `size-limit` CI gate prevents silent bundle bloat (standard at Vercel, Shopify, Airbnb)
- Combined approach addresses the audit's 0 `useCallback` / 0 `React.memo` finding without adding manual boilerplate

**Consequences:**
- `babel-plugin-react-compiler` (or Vite equivalent) must be added to the build pipeline
- `vite.config.js` must define `build.rollupOptions.output.manualChunks` for vendor splitting
- `size-limit` package and `.size-limit.json` config must be added with per-chunk budgets
- CI pipeline must run `npx size-limit` and fail on budget violations

---

### D5: Mobile Platform → React Native (Expo)

**Decision:** Build the mobile app using **React Native with Expo SDK 53+**.

**Rationale:**
- Industry standard for fintech mobile (Robinhood, Coinbase, Wealthfront, Bloomberg, Midas Turkey)
- ~45% code reuse from existing codebase: Zustand stores (2), TanStack Query hooks (27), Zod schemas, API client, TypeScript types, formatters
- NativeWind 4 ports the 53 design tokens directly, preserving Design Token Invariance
- Expo managed workflow provides OTA updates, push notifications, biometrics, and secure storage out of the box
- Existing mobile UX patterns (BottomTabBar, Progressive Disclosure, touch targets, Slide-to-Confirm) translate directly to native equivalents

**Consequences:**
- Monorepo restructuring required (see D8)
- Platform-specific adapters needed for: navigation (React Navigation), animations (Reanimated), charts (wagmi-charts), auth storage (expo-secure-store)
- Radix UI components are DOM-only — native equivalents must be built or sourced
- `framer-motion` → `react-native-reanimated` migration for the mobile package
- App Store / Google Play distribution pipeline must be set up

---

### D6: Agentic UI → Vercel AI SDK

**Decision:** Integrate **Vercel AI SDK** (`ai` package) for streaming agentic chat capabilities.

**Rationale:**
- Industry standard for streaming AI chat in React (used by Perplexity, v0, Vercel)
- `useChat` hook handles SSE streaming, tool-call rendering, and structured output natively
- Zod 4 (already installed) integrates directly for type-safe agent response validation
- Lightweight (~15KB) — minimal bundle impact compared to alternatives like CopilotKit
- FastAPI backend can expose a `/chat` endpoint with `StreamingResponse` that the SDK consumes
- Existing `SlideToConfirm` component can gate agent-proposed trade actions

**Consequences:**
- `ai` and `@ai-sdk/react` packages added to dependencies
- FastAPI must expose a streaming `/chat` endpoint proxying to LLM provider
- Tool definitions must be created mapping to signal engine, portfolio, and backtest modules
- SSE endpoint must be allowlisted in CSP

---

### D7: Internationalization → `react-i18next` (Full Extraction)

**Decision:** Implement **`react-i18next`** with full string extraction into namespaced JSON translation files.

**Rationale:**
- `react-i18next` is the most widely used i18n library in the React ecosystem
- Full upfront extraction (vs incremental) eliminates the mixed-language ARIA label problem immediately
- Namespace-per-feature pattern aligns with the layer-based architecture
- Enables future localization without refactoring
- Consistent language in ARIA labels is a WCAG compliance requirement for screen readers

**Consequences:**
- `react-i18next`, `i18next`, and `i18next-browser-languagedetector` added to dependencies
- Translation JSON files organized as `locales/tr/<namespace>.json`
- All hardcoded Turkish strings extracted (estimated 200-300 strings across 21+ components)
- ARIA labels standardized to a single language per locale
- Number and date formatting migrated to `Intl.NumberFormat` / `Intl.DateTimeFormat` via i18next formatters
- 5-day effort estimate

---

### D8: Monorepo → Turborepo + pnpm Workspaces

**Decision:** Restructure as a **Turborepo monorepo with pnpm workspaces**.

**Rationale:**
- Industry standard at Vercel (who maintain Turborepo), used by Netflix, Shopify, and modern fintech
- Build caching and parallel execution reduce CI times as package count grows (web + mobile + shared)
- pnpm's strict dependency isolation prevents phantom dependency issues
- `packages/shared/` can export stores, hooks, schemas, types, and formatters consumed by both web and mobile

**Target structure:**
```
packages/
  shared/    → Zustand stores, TanStack Query hooks, Zod schemas, API client, types, formatters
  web/       → Current dashboard-client (React + Vite)
  mobile/    → New Expo React Native app
apps/
  api/       → FastAPI backend (Python, unchanged)
```

**Consequences:**
- Migration from npm to pnpm
- `turbo.json` pipeline configuration
- `packages/shared/` extracted from current `dashboard-client/src/`
- Import paths in web app updated to use `@medici/shared`
- CI pipeline updated for Turborepo caching

---

### D9: Testing Coverage → 80/70 Fintech Standard

**Decision:** Raise coverage thresholds to **80% lines/statements/functions, 70% branches**.

**Rationale:**
- Industry standard threshold at Bloomberg, Interactive Brokers, and major fintech engineering guidelines
- Achievable with current 35 test files + testing the 8 untested modals
- 70% branch coverage (up from 60%) catches more edge case paths in financial logic

**Consequences:**
- `vitest.config.ts` thresholds updated
- 8 untested modals need test files: TradeModal, KapDetailModal, CurrencyDetailModal, EquityDetailModal, FundDetailModal, IPODetailModal, ConfirmDialog, SettingsModal (estimated list)
- Storybook story coverage should increase from 35% to ≥80% (11+ new stories)
- CI pipeline will fail on threshold violations

---

## Summary of Decisions

| # | Decision | Priority |
|---|----------|----------|
| D1 | HttpOnly cookie sessions | P0 |
| D2 | Server-side CSP headers | P0 |
| D3 | Sentry error telemetry | P1 |
| D4 | React Compiler + manual chunks + size-limit | P0 |
| D5 | React Native (Expo) mobile app | P2 |
| D6 | Vercel AI SDK for agentic chat | P2 |
| D7 | `react-i18next` full extraction | P1 |
| D8 | Turborepo + pnpm workspaces monorepo | P1 |
| D9 | 80/70 coverage thresholds | P1 |

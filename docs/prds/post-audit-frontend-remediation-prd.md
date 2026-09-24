# PRD: Post-Audit Frontend Remediation & Quality Hardening

**Document ID:** `PRD-2026-007`  
**Status:** In Review  
**Author:** Antigravity  
**Target Version:** v1.3.0  
**Related Specs & ADRs:** [ADR 0026](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0026-fintech-ergonomics-and-emergency-safety-architecture.md), [ADR 0027](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0027-widget-fault-domains-and-reverse-trial-conversion.md), [ADR 0029](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0029-mobile-first-regression-testing-and-viewport-invariance.md), [ADR 0030](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0030-frontend-audit-remediation-architecture.md), [ADR 0032](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0032-post-audit-remediation-remaining-gaps.md)

---

## 1. Problem Statement

Following the regeneration of the comprehensive 14-dimension frontend audit for `src/dashboard-client/` (overall score: **87/100**), the primary architectural security and resilience foundations have been successfully validated: HttpOnly cookie session auth, CSP headers, Sentry telemetry, React 19 Compiler auto-memoization, 6-chunk vendor bundle splitting, Vercel AI SDK streaming, and 80/80/80/70 test coverage gates.

However, several critical quality, accessibility, visual performance, and developer experience gaps remain unresolved:

1. **Font Loading Silent Failure:** Google Fonts preconnect links exist in `index.html`, but actual stylesheet tags or local `@fontsource` packages are absent, causing browsers to fall back to generic system typefaces on client machines lacking Outfit or JetBrains Mono.
2. **WCAG 2.1 SC 3.1.2 Accessibility Failure:** Screen reader `aria-label` attributes across production components mix hardcoded English and hardcoded Turkish with zero `lang` context, causing screen readers (VoiceOver, NVDA) to pronounce foreign strings with incorrect phonetics.
3. **Partial Translation Degradation:** While `react-i18next` is configured with dual locales (`tr`/`en`) and 4 namespaces, only ~13% of production components are wired to `useTranslation`. Toggling to English leaves ~87% of views in Turkish, creating a jarring, broken user experience.
4. **CSP Script Permissiveness:** The Content Security Policy serves `script-src 'self' 'unsafe-inline'`, which fails modern OWASP and PCI DSS v4.0 script authorization standards for financial applications.
5. **Dashboard Widget Test Deficit:** 4 of the 8 core dashboard widgets (`TradeHistoryTable`, `KapDisclosures`, `ValorTimeline`, `PriceHistoryChart`) lack dedicated unit/component tests, leaving critical user-facing trade records and sanitization routines vulnerable to regressions.
6. **Architectural Drift Risk:** `src/dashboard-client` lacks automated dependency boundary enforcement, leaving the project vulnerable to layer leakage (e.g. primitives importing from widgets or stores importing from hooks).
7. **Developer Observability & Environment Blindspots:** Neither Zustand nor TanStack Query devtools are enabled, and `src/dashboard-client` lacks an `.env.example` file.
8. **Agentic UI Inaccessibility from Data Views:** The AI agent exists strictly inside a drawer (`AgentChatDrawer.tsx`) without contextual "Explain This" triggers on core widgets like signals or portfolio holdings.

---

## 2. Goals and Non-Goals

### Goals
- **P0: Self-Hosted Font Loading:** Eliminate third-party font CDN dependency and FOIT/FOUT by embedding `@fontsource-variable/outfit`, `@fontsource-variable/inter`, and `@fontsource-variable/jetbrains-mono` directly into the Vite build bundle.
- **P0: WCAG 2.1 AA ARIA Standardization:** Migrate 100% of hardcoded `aria-label` attributes to dynamic `t('aria.*')` translations in `en/common.json` and `tr/common.json`.
- **P1: Core Component i18n Wiring:** Wire `useTranslation` into all 5 high-visibility dashboard widgets and the 10 domain modals, preserving authentic Turkish financial terminology (Valör, Stopaj, KAP) with clear parenthetical English equivalents.
- **P1: Nonce-Based CSP Hardening:** Upgrade server-side CSP middleware to inject dynamic cryptographic nonces for `<script>` tags while retaining necessary `unsafe-inline` for CSS utility styles.
- **P1: Complete Dashboard Widget Test Suite:** Write Vitest unit test suites for `TradeHistoryTable`, `KapDisclosures`, `ValorTimeline`, and `PriceHistoryChart` to achieve 100% (8/8) dashboard widget test coverage.
- **P1: Developer Environment Documentation:** Provide a documented `.env.example` file specifying all Vite environment variables.
- **P2: Architectural Boundary Enforcement:** Integrate `dependency-cruiser` into `npm run validate` to enforce strict acyclic layer boundaries without adding ESLint overhead.
- **P2: DevTools Integration:** Add Zustand `devtools` middleware and `ReactQueryDevtools` guarded strictly by `import.meta.env.DEV`.
- **P2: Contextual Agentic Triggers:** Implement `<Sparkles>` "Explain This" contextual actions on `ActiveSignals`, `PortfolioOverview`, and `HoldingsTable` that launch `AgentChatDrawer` with pre-filled analytical prompts.
- **P2: Mobile PWA Fallback:** Add `vite-plugin-pwa` to provide an offline-capable mobile shell and app manifest.

### Non-Goals
- Full string extraction of complex, low-visibility parameter fields in `BacktestForm` or `Strategies` (deferred to P3 / international market expansion).
- Replacing `vi.mock` and Playwright `page.route` with Mock Service Worker (MSW).
- Implementing light mode or Right-to-Left (RTL) Arabic/Hebrew script support.
- Bootstrapping the full React Native (Expo) package (tracked in a dedicated mobile architecture PRD).

---

## 3. User Stories / Use Cases

### User Story 1: Visually Impaired Investor (Screen Reader Phonetics)
> *"As a visually impaired user navigating the Medici dashboard with VoiceOver or NVDA, I need all interactive controls and status badges to announce themselves in my selected application language, so that Turkish controls are not pronounced with distorted English phonetics or vice-versa."*

### User Story 2: International Institutional Trader (Bilingual Context)
> *"As an English-speaking analyst auditing BIST equities, I want to toggle the UI to English and see primary navigation, dashboard cards, and modal dialogs consistently translated, while retaining standard exchange identifiers (e.g. Valör T+2, Stopaj, KAP), so that I can interpret Turkish clearing mechanics accurately."*

### User Story 3: Frontend Engineer (Visual & Typeface Consistency)
> *"As a frontend developer or end-user on an offline or firewalled corporate workstation, I want Outfit and JetBrains Mono typography to render accurately without relying on Google's external font servers, ensuring zero FOUT and 100% Design Token Invariance."*

### User Story 4: Security & Compliance Officer (XSS & Script Authorization)
> *"As a security officer auditing Medici under SOC 2 and OWASP Top 10 standards, I require all client scripts to be authorized via cryptographic nonces rather than blanket unsafe-inline permissions, minimizing XSS attack surface."*

### User Story 5: Quantitative Investor (Contextual AI Insights)
> *"As an investor inspecting an RSI divergence on THYAO in Active Signals, I want a 1-click 'Explain This' button on the signal card that opens the AI assistant with that ticker pre-loaded, rather than having to manually open the drawer and re-type the prompt."*

---

## 4. Acceptance Criteria

| # | Requirement | Acceptance Criteria | Priority |
| :--- | :--- | :--- | :---: |
| **AC-01** | **Self-Hosted Font Loading** | `@fontsource-variable/outfit`, `@fontsource-variable/inter`, and `@fontsource-variable/jetbrains-mono` imported in `main.tsx`. Preconnect tags removed from `index.html`. Zero external Google Fonts network calls during page load. | **P0** |
| **AC-02** | **ARIA Label Translation** | 100% of `aria-label` attributes across `src/components/` resolve via `t('aria.*')`. Zero hardcoded English/Turkish label strings. `e2e/a11y.spec.ts` passes with zero axe violations in both TR and EN modes. | **P0** |
| **AC-03** | **Core Dashboard i18n Wiring** | `HoldingsTable`, `MarketOverview`, `ActiveSignals`, `KapDisclosures`, and `TradeHistoryTable` utilize `useTranslation`. Switching between TR and EN translates all widget headers, column headers, and action buttons. | **P1** |
| **AC-04** | **Modal i18n Wiring** | All 10 domain modals (`BalanceModal`, `TradeModal`, `KapDetailModal`, etc.) use `useTranslation` for modal titles, input labels, error hints, and confirm/cancel buttons. | **P1** |
| **AC-05** | **Bilingual Financial Glossing** | Turkish domain concepts (Valör, Stopaj, KAP) display with clear English explanatory glosses in EN locale (e.g. *"Value Date (Valör)"*, *"Withholding Tax (Stopaj)"*). | **P1** |
| **AC-06** | **Nonce-Based CSP Header** | FastAPI middleware generates a cryptographically random base64 nonce per request (`script-src 'self' 'nonce-{random}' https://browser.sentry-cdn.com`). `unsafe-inline` removed from `script-src`. `style-src` retains `unsafe-inline`. `e2e/security-headers.spec.ts` verifies valid nonce headers. | **P1** |
| **AC-07** | **Dashboard Widget Unit Tests** | Dedicated unit test files created: `TradeHistoryTable.test.tsx`, `KapDisclosures.test.tsx`, `ValorTimeline.test.tsx`, and `PriceHistoryChart.test.tsx`. 100% of dashboard widgets have passing Vitest tests. | **P1** |
| **AC-08** | **Environment Sample Configuration** | `src/dashboard-client/.env.example` committed with documented variables: `VITE_API_URL`, `VITE_SENTRY_DSN`, `VITE_ENABLE_MOCK_API`. | **P1** |
| **AC-09** | **Acyclic Layer Boundary Enforcement** | `dependency-cruiser` configured via `.dependency-cruiser.cjs`. Forbids `ui/` from importing `dashboard/` or `modals/`, forbids `stores/` from importing `hooks/`, and forbids `hooks/` from importing `components/`. Runs in `npm run validate`. | **P2** |
| **AC-10** | **Dev-Only DevTools** | `ReactQueryDevtools` and Zustand `devtools` middleware active when `import.meta.env.DEV === true`. In production builds (`vite build`), devtools are tree-shaken and add 0 bytes. | **P2** |
| **AC-11** | **Contextual Agentic Triggers** | `ActiveSignals`, `PortfolioOverview`, and `HoldingsTable` render `<Button variant="ghost" size="sm">` with `<Sparkles />` icon. Clicking triggers `openAgentWithPrompt(prompt)` in `useModalStore` or `AgentChatDrawer`, auto-populating query context. | **P2** |
| **AC-12** | **Mobile PWA Bridge** | `vite-plugin-pwa` generates web app manifest, standard icons, and service worker caching static assets (`hero.png`, fonts, vendor bundles). | **P2** |

---

## 5. Technical Architecture & Constraints

- **Language & Runtime:** TypeScript 7.0+, React 19.2+, Node.js 22+.
- **Build & Optimization:** Vite 8.2+ with `@tailwindcss/vite`, `babel-plugin-react-compiler` (`target: '19'`), and Rollup manual vendor chunks (`vendor-charts`, `vendor-motion`, `vendor-forms`, `vendor-query`, `vendor-radix`, `vendor-sentry`).
- **Bundle Budgets:** Enforced via `size-limit` in `npm run validate` (Initial Entry $\le 110\text{ KB}$, Charts $\le 150\text{ KB}$, Motion $\le 50\text{ KB}$, Forms $\le 55\text{ KB}$, Query $\le 25\text{ KB}$, Sentry $\le 85\text{ KB}$).
- **State Management Taxonomy:** Zustand 5 for client state (`useAuthStore`, `useModalStore`); TanStack Query 5 for server queries and cache invalidation.
- **Styling Standards:** Tailwind CSS v4 `@theme` design tokens in `src/index.css`. Absolute adherence to *Design Token Invariance* (no arbitrary bracket colors or raw CSS variables).
- **Security Invariants:**
  - *HttpOnly Session Invariance:* Authentication tokens never stored in client localStorage or sessionStorage.
  - *Double-Submit CSRF:* `medici_csrf` cookie + `X-CSRF-Token` request header on mutating calls.
  - *DOMPurify Sanitization:* Compulsory sanitization on all raw HTML disclosure payloads.

---

## 6. Dependencies & Module Boundaries

| Module / File Path | Architectural Scope | Key Modifications |
| :--- | :--- | :--- |
| **`src/dashboard-client/index.html`** | HTML Entrypoint | Remove Google Fonts preconnect tags; add PWA manifest links. |
| **`src/dashboard-client/src/main.tsx`** | Application Root | Import `@fontsource-variable/*` fonts; conditionally render `ReactQueryDevtools`. |
| **`src/dashboard-client/src/locales/{en,tr}/*.json`** | Localization Dictionaries | Expand `aria`, `dashboard`, `modals` namespaces with unified terminology. |
| **`src/dashboard-client/src/components/ui/`** | UI Design System | Update `Button`, `Modal`, `BottomTabBar` to resolve dynamic ARIA strings via `useTranslation`. |
| **`src/dashboard-client/src/components/dashboard/`** | Dashboard Widgets | Wire `useTranslation` into 5 widgets; add contextual AI trigger buttons. |
| **`src/dashboard-client/src/components/modals/`** | Domain Dialogs | Wire `useTranslation` into all 10 modal dialogs. |
| **`src/dashboard-client/src/stores/useAuthStore.ts`** | Client Auth Store | Wrap store with `devtools` middleware in `import.meta.env.DEV`. |
| **`src/dashboard-client/src/components/agent/`** | Agentic UI | Support context ticker / prompt hydration from external widget triggers. |
| **`src/dashboard-client/.dependency-cruiser.cjs`** | Architecture Linter | Define strict dependency boundaries and layer rules. |
| **`src/dashboard/middleware.py` (FastAPI)** | Backend Security | Implement cryptographic CSP nonce generation and response header injection. |
| **`src/dashboard-client/vite.config.js`** | Build Pipeline | Add `vite-plugin-pwa`; configure dev-server CSP nonce pass-through. |

---

## 7. Security, Accessibility & Performance Considerations

### Security & Sanitization
- **Script Nonce Integrity:** Script nonces generated via Python `secrets.token_urlsafe(16)` per HTTP request and injected into `<script nonce="...">` tags, mitigating inline script injection.
- **XSS Containment in KAP:** All incoming KAP announcement payloads sanitized via `DOMPurify.sanitize()` and anchor links validated against `javascript:` URLs via `isSafeUrl()`.
- **PII Scrubbing:** Sentry telemetry maintains active scrubbing of `Authorization`, `Cookie`, and `X-CSRF-Token` headers in `src/instrumentation.ts`.

### Accessibility (a11y)
- **WCAG 2.1 AA Compliance:** Automated regression scans via `@axe-core/playwright` across `/`, `/login`, `/backtest`, and `/strategies`.
- **Phonetic Fidelity:** Screen readers announce labels matching document locale, eliminating pronunciation discordance.
- **Ergonomic Touch Boundaries:** Enforce $44 \times 44\text{ px}$ minimum touch targets on all interactive controls (`Button`, `BottomTabBar`, contextual AI triggers).

### Performance & Core Web Vitals
- **Zero Third-Party Font Blocking:** Self-hosted WOFF2 variable fonts eliminate DNS lookup and TLS negotiation latency with Google servers, improving Largest Contentful Paint (LCP).
- **Layout Shift Immunity:** Paired `--font-main` fallbacks and CSS `font-display: swap` ensure zero Cumulative Layout Shift (CLS).
- **Zero Production DevTools Overhead:** Tree-shaken devtools ensure production bundle budgets remain within strict `.size-limit.json` constraints.

---

## 8. Rollout, Testing & Verification Plan

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart TD
    subgraph Phase 1: P0 Foundation [Phase 1: P0 Foundation]
        T1["T01: Install @fontsource & clean index.html"] --> T2["T02: Standardize all ARIA labels onto t()"]
        T2 --> V1["Verify: axe tests & font build"]
    end

    subgraph Phase 2: P1 Core Hardening [Phase 2: P1 Core Hardening]
        V1 --> T3["T03: Wire useTranslation to 5 widgets & 10 modals"]
        T3 --> T4["T04: Implement 4 dashboard widget unit test suites"]
        T4 --> T5["T05: FastAPI CSP nonce middleware & Vite alignment"]
        T5 --> T6["T06: Add .env.example documentation"]
        T6 --> V2["Verify: npm run validate:full (Coverage 80/70 & E2E)"]
    end

    subgraph Phase 3: P2 Governance & DX [Phase 3: P2 Governance & DX]
        V2 --> T7["T07: Configure dependency-cruiser boundary rules"]
        T7 --> T8["T08: DevTools integration (Zustand + TanStack)"]
        T8 --> T9["T09: Contextual AI triggers on widgets"]
        T9 --> T10["T10: PWA manifest & offline service worker"]
        T10 --> V3["Final Sign-Off: npm run validate:full & audit score 95+"]
    end
```

### Verification Quality Gates
1. **Static Typecheck & Lint:** `npm run typecheck` (`tsc --noEmit`) and `npm run lint` (`oxlint src/`) return 0 errors.
2. **Formatting & Class Sorting:** `npm run format:check` returns clean diffs.
3. **Unit Test Coverage:** `npm run test:coverage` asserts lines $\ge 80\%$, statements $\ge 80\%$, functions $\ge 80\%$, branches $\ge 70\%$.
4. **Bundle Budgets:** `npm run size` verifies all 6 chunks remain strictly under `.size-limit.json` caps.
5. **Architectural Guard:** `npx depcruise --config .dependency-cruiser.cjs src` reports 0 boundary violations.
6. **E2E Test Suites:** `npm run test:e2e` executes all 9 Playwright specs across Chromium, simulated iPhone 14, and Pixel 7 viewports with 100% pass rate.

# ADR 0032 — Post-Audit Remediation: Remaining Gaps

**Date:** 2026-09-19  
**Status:** Proposed  
**Deciders:** Product Owner + Antigravity AI  
**Source:** Regenerated Frontend Audit (2026-09-18, 87/100) — Grill-With-Docs Session  
**Supersedes:** ADR 0030 decisions D2 (partial), D5, D7, D8 (refines scope/priority)

---

## Context

The regenerated frontend audit scored Medici's dashboard-client at **87/100** (up from 76/100 in the original). Six of the nine ADR 0030 decisions (D1, D2, D3, D4, D6, D9) have been fully implemented. This ADR records decisions for the **remaining remediation gaps** based on a Socratic stress-test applying industry standards (WCAG 2.1, OWASP, Core Web Vitals, SOC 2, MiFID II, fintech precedent).

---

## Decisions

### D1: Font Loading → Self-Hosted via @fontsource

**Decision:** Replace missing Google Fonts stylesheet `<link>` with self-hosted `@fontsource-variable` packages for Outfit, Inter, and JetBrains Mono. Remove preconnect tags from `index.html`.

**Rationale:**
- Google Core Web Vitals guidelines recommend self-hosting to eliminate third-party CDN SPOF and improve LCP.
- `@fontsource-variable` packages are tree-shakeable — only includes weights/styles actually used.
- Standard practice at Vercel, Next.js, and Remix ecosystems.
- Eliminates current silent fallback to system fonts on machines without these typefaces installed.

**Consequences:**
- 3 npm packages added to dependencies (~200KB total, loaded once and cached)
- Fonts imported in `main.tsx` and bundled with the application
- Preconnect tags in `index.html` removed (no longer needed)
- Google Fonts `style-src` allowlist in CSP can be removed

---

### D2: ARIA Labels → i18next Key Resolution

**Decision:** Standardize **all** `aria-label` attributes to resolve via `t()` keys from `react-i18next`, eliminating mixed-language hardcoded labels.

**Rationale:**
- WCAG 2.1 SC 3.1.2 (Level AA) requires identifying the human language of content. Mixed English/Turkish aria-labels without `lang` attributes cause screen readers (VoiceOver, NVDA) to pronounce foreign text with incorrect phonetics.
- The existing `aria` namespace in `en/common.json` already contains ~12 keys. Expanding to cover all ~30 hardcoded labels is a focused effort.
- This is a **compliance requirement**, not a preference.

**Consequences:**
- ~30 hardcoded `aria-label` strings replaced with `t('aria.*')` calls across ~15 files
- `aria` namespace expanded in both `en/common.json` and `tr/common.json`
- Screen reader testing recommended after migration to verify pronunciation

---

### D3: i18n Scope → Core Components First, Not Full Extraction

**Decision:** Wire `useTranslation` into the remaining **dashboard widgets and modal surfaces** (~15 components). Defer full extraction of backtest/strategy/optimizer strings to P2.

**Rationale:**
- Medici is a single-market platform (BIST/TEFAS/KAP). Turkish fintech precedent (Midas, Matriks, Papara) ships in the primary market language first.
- Partial Translation Degradation — switching to English with ~87% untranslated strings creates a worse UX than no English option. Focusing on visible surfaces (dashboard, modals, navigation) ensures English is usable for the ~5% of users who need it.
- Domain-specific terms (Valör, Stopaj, KAP) will be preserved in both locales with parenthetical English clarification, following Bloomberg Terminal's approach.

**Consequences:**
- ~50-75 new translation keys added across dashboard widgets and modal titles/buttons
- Backtest form labels, optimizer parameters, and strategy configuration strings remain hardcoded (Turkish) for now
- Full extraction deferred until second-market entry or user demand signals

---

### D4: CSP Hardening → Nonce-Based for Scripts

**Decision:** Migrate `script-src` from `'unsafe-inline'` to nonce-based CSP. Retain `style-src 'unsafe-inline'` for Tailwind/Radix/Framer Motion compatibility.

**Rationale:**
- OWASP CSP Cheat Sheet: "Avoid `unsafe-inline` for script-src." Google CSP Evaluator flags it as HIGH severity.
- PCI DSS v4.0 Requirement 6.4.3 requires script authorization — nonce-based CSP satisfies this.
- `style-src 'unsafe-inline'` is accepted by OWASP as LOW severity when using utility-class CSS frameworks.
- Google, Stripe, and Shopify all use this dual approach (nonce for scripts, unsafe-inline for styles).

**Consequences:**
- FastAPI middleware generates cryptographic nonce per request, injects into HTML `<script>` tags
- Vite HMR in dev mode needs nonce injection for development builds
- Deploy as `Content-Security-Policy-Report-Only` for 1 week before enforcement
- `report-to` directive added pointing to Sentry CSP endpoint

---

### D5: Dashboard Widget Tests → Complete Coverage

**Decision:** Add unit tests for the 4 untested dashboard widgets: TradeHistoryTable, KapDisclosures, ValorTimeline, PriceHistoryChart.

**Rationale:**
- SOC 2 Type II requires evidence that user-facing financial data displays are tested for accuracy.
- KapDisclosures renders DOMPurify-sanitized HTML — security-critical test path.
- TradeHistoryTable displays executed trades with prices/amounts — financial accuracy critical.

**Consequences:**
- 4 new test files in `src/components/dashboard/__tests__/`
- Dashboard widget test coverage goes from 4/8 (50%) to 8/8 (100%)

---

### D6: Import Boundaries → dependency-cruiser

**Decision:** Use `dependency-cruiser` for architectural boundary enforcement instead of adding ESLint alongside OxLint.

**Rationale:**
- Adding ESLint purely for `eslint-plugin-boundaries` contradicts the OxLint adoption decision and creates tooling duplication.
- `dependency-cruiser` runs independently — integrates into `npm run validate` without conflicting with OxLint.
- Used by ING Bank, Philips, and major European enterprises for architectural governance.
- Generates visual dependency graphs useful for architecture reviews.

**Consequences:**
- `dependency-cruiser` added to devDependencies
- `.dependency-cruiser.cjs` config enforcing: `ui/` ↛ `dashboard/`, `hooks/` ↛ `components/`, `stores/` ↛ `hooks/`
- Added to `validate` pipeline
- Visual graph generation available via `npx depcruise --output-type dot src/ | dot -T svg > dependency-graph.svg`

---

### D7: Mobile Native → React Native (Expo), PWA Bridge

**Decision:** Confirm React Native (Expo SDK 53+) for native app. Add `vite-plugin-pwa` as P3 interim bridge.

**Rationale:**
- Turkey: ~98% smartphone penetration, ~68% Android / ~32% iOS. App Store presence is critical for fintech user acquisition.
- Turkish fintech precedent: Midas (React Native), Papara (native), Getir Finans (native). All have native apps.
- PWAs cannot access biometrics, secure enclave, or reliable push notifications — requirements for financial apps.
- ~50% code reuse from existing web codebase (stores, hooks, schemas, API client, types, i18n, agent transport).

**Consequences:**
- Monorepo restructuring (Turborepo + pnpm) is a prerequisite
- `packages/shared/` must be extracted before mobile development begins
- Platform-specific adapters: React Navigation, Reanimated, expo-secure-store, NativeWind 4
- PWA provides minimal offline shell for mobile browser discovery

---

### D8: DevTools → Dev-Only Conditional Loading

**Decision:** Add Zustand `devtools` middleware and `ReactQueryDevtools` with `import.meta.env.DEV` guards.

**Rationale:**
- Both Zustand and TanStack Query documentation recommend devtools for development.
- `@tanstack/react-query-devtools` ships with production build guards (~3KB lazy loaded in dev).
- Zustand devtools middleware adds <1KB and conditionally connects to Redux DevTools extension.

**Consequences:**
- `@tanstack/react-query-devtools` added to devDependencies
- Both store files wrapped in `devtools()` middleware with `enabled: import.meta.env.DEV`
- Zero production bundle impact

---

### D9: MSW → Deferred

**Decision:** Do **not** adopt MSW at this time. Current `vi.mock()` + Playwright `page.route()` approach is sufficient.

**Rationale:**
- Testing Library creator Kent C. Dodds: "If your tests don't cross the network boundary, you don't need MSW."
- Current test suite mocks at the hook level (unit) and network level (E2E) — both are legitimate industry patterns.
- SOC 2 requires evidence of testing, not specific mocking strategies.
- **Revisit when**: introducing an integration test layer or encountering flaky tests due to mock coupling.

**Consequences:**
- No immediate action
- Document as a future consideration in CONVENTIONS.md testing section

---

### D10: Agentic UI → Contextual Widget Triggers

**Decision:** Add contextual "Explain This" icon triggers on key dashboard widgets that open `AgentChatDrawer` with pre-filled prompts. Defer CopilotKit.

**Rationale:**
- Bloomberg and Robinhood (2025-2026) embed AI insights contextually within data views, not just standalone chat panels.
- The existing `AgentChatDrawer` already supports `initialPrompt` — contextual triggers require zero new infrastructure.
- CopilotKit (~50KB) is overkill when contextual prompts can be achieved with a `<Button>` + `onClick`.

**Consequences:**
- Small `<Sparkles>` icon added to ActiveSignals, PortfolioOverview, HoldingsTable widgets
- `AgentChatDrawer` opened with contextual `initialPrompt` (e.g., "Analyze my portfolio allocation")
- No new dependencies
- Defer CopilotKit until evidence of demand for inline (non-drawer) AI responses

---

## Summary

| Priority | Decisions | Total Effort |
|---|---|---|
| **P0** | D1 (Font loading), D2 (ARIA labels) | 2.5 days |
| **P1** | D3 (i18n wiring), D4 (CSP nonce), D5 (Widget tests), `.env.example` | 7.5 days |
| **P2** | D6 (dep-cruiser), D7 (RN + PWA), D8 (DevTools), D10 (Contextual agent) | ~3.5 weeks |
| **P3/Deferred** | D9 (MSW), Full i18n extraction, RTL, Light theme, Mutation testing | Backlog |

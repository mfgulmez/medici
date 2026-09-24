# Engineering Specification: Post-Audit Frontend Remediation & Quality Hardening

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Author:** Antigravity  
**Target Version:** v1.3.0  
**Related PRD:** [PRD-2026-007](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/prds/post-audit-frontend-remediation-prd.md)  
**Related ADRs:** [ADR 0032](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0032-post-audit-remediation-remaining-gaps.md), [ADR 0030](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0030-frontend-audit-remediation-architecture.md), [ADR 0026](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0026-fintech-ergonomics-and-emergency-safety-architecture.md), [ADR 0027](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0027-widget-fault-domains-and-reverse-trial-conversion.md)

---

## 1. Technical Problem Statement

The regenerated 14-dimension audit scored Medici's frontend (`src/dashboard-client/`) at **87/100**, validating key architectural strengths (HttpOnly session cookies, Sentry telemetry, React 19 Compiler auto-memoization, 6-vendor manualChunks, Vercel AI SDK streaming, and 80/80/80/70 test coverage gates). However, 10 concrete technical defects and developer experience ceilings remain:

1. **Font Loading Silent Failure:** `index.html` has Google Fonts preconnect tags but no stylesheet `<link>`, nor are font packages installed. Browsers fall back to generic system fonts on systems without Outfit or JetBrains Mono.
2. **WCAG 2.1 SC 3.1.2 ARIA Phonetic Failure:** Screen reader `aria-label` attributes mix hardcoded English and hardcoded Turkish without `lang` attributes, causing screen readers (VoiceOver, NVDA) to pronounce foreign text with distorted phonetics.
3. **Partial Translation Degradation:** `react-i18next` is configured with 4 namespaces, but only ~13% of components use `useTranslation`. Switching to English leaves ~87% of views in Turkish.
4. **Permissive Script CSP:** `src/dashboard/middleware/security_headers.py` and `vite.config.js` serve `script-src 'self' 'unsafe-inline'`, violating OWASP and PCI DSS v4.0 script authorization standards.
5. **Dashboard Widget Test Deficit:** 4 of 8 dashboard widgets (`TradeHistoryTable`, `KapDisclosures`, `ValorTimeline`, `PriceHistoryChart`) have zero test files, leaving table pagination, HTML sanitization, and clearing date logic uncovered.
6. **Architectural Drift Risk:** No automated boundary enforcement prevents `src/components/ui/` from importing domain widgets or `src/stores/` from importing query hooks.
7. **Developer Observability Blindspot:** Zustand and TanStack Query DevTools are missing, and no `.env.example` exists.
8. **Contextual AI Isolation:** The AI agent drawer cannot be invoked with context from specific widgets (e.g. 1-click "Explain this signal" on `ActiveSignals`).
9. **Mobile Web Resilience:** Absence of an offline-ready service worker and Web App Manifest for mobile browser discovery.

---

## 2. Proposed Architecture Changes

```mermaid
%%{init: {'theme': 'dark'}}%%
graph TD
    subgraph Client [src/dashboard-client]
        Main["main.tsx (Self-Hosted Fonts & QueryDevtools)"]
        Layout["Layout.tsx (Contextual Agent Hydration)"]
        Widgets["Dashboard Widgets (i18n & Sparkles Triggers)"]
        Modals["10 Domain Modals (i18n Wiring)"]
        Stores["useModalStore / useAuthStore (DevTools Middleware)"]
        Locales["src/locales/{en,tr}/*.json (Unified Terminology & ARIA)"]
        DepCruise[".dependency-cruiser.cjs (Layer Boundary Linter)"]
    end

    subgraph Backend [src/dashboard]
        CSPMiddleware["middleware/security_headers.py (Cryptographic Nonce Generator)"]
    end

    Main --> Widgets
    Layout --> Stores
    Widgets --> Locales
    Modals --> Locales
    CSPMiddleware --> Main
```

### Module Boundaries & File Impacts

| Layer / Module | Target File Path | Action | Description |
| :--- | :--- | :---: | :--- |
| **Fonts** | `src/dashboard-client/index.html` | `MODIFY` | Remove Google Fonts preconnect tags; add PWA manifest. |
| **Fonts** | `src/dashboard-client/src/main.tsx` | `MODIFY` | Import `@fontsource-variable/{outfit,inter,jetbrains-mono}`. |
| **Accessibility** | `src/dashboard-client/src/locales/{en,tr}/common.json` | `MODIFY` | Add ~30 localized `aria.*` keys. |
| **Accessibility** | `src/components/{ui,dashboard,modals,agent,layout}/` | `MODIFY` | Standardize all `aria-label`s to `t('aria.*')`. |
| **i18n** | `src/components/dashboard/*.tsx` (5 files) | `MODIFY` | Wire `useTranslation` to remaining widgets with financial glossing. |
| **i18n** | `src/components/modals/*.tsx` (10 files) | `MODIFY` | Wire `useTranslation` to all modal dialogs. |
| **Security** | `src/dashboard/middleware/security_headers.py` | `MODIFY` | Implement per-request base64 cryptographic CSP nonces. |
| **Security** | `src/dashboard-client/vite.config.js` | `MODIFY` | Align dev CSP headers and integrate `vite-plugin-pwa`. |
| **Testing** | `src/components/dashboard/__tests__/*.test.tsx` (4 files) | `NEW` | Unit test suites for remaining 4 dashboard widgets. |
| **Governance** | `src/dashboard-client/.dependency-cruiser.cjs` | `NEW` | Acyclic layer dependency boundary configuration. |
| **DX** | `src/dashboard-client/.env.example` | `NEW` | Documented environment variables template. |
| **DX** | `src/dashboard-client/src/main.tsx` | `MODIFY` | Conditionally mount `ReactQueryDevtools` in DEV mode. |
| **DX** | `src/dashboard-client/src/stores/use*.ts` (2 files) | `MODIFY` | Wrap stores in `devtools` middleware when `import.meta.env.DEV`. |
| **Agentic UI** | `src/dashboard-client/src/components/layout/Layout.tsx` | `MODIFY` | Pass `modalData` (contextTicker, initialPrompt) to `AgentChatDrawer`. |
| **Agentic UI** | `src/components/dashboard/{ActiveSignals,PortfolioOverview,HoldingsTable}.tsx` | `MODIFY` | Add `<Sparkles />` "Explain This" contextual trigger buttons. |

---

## 3. Work Package Specifications

### WP-01: Self-Hosted Font Loading (`@fontsource`) — P0

#### Dependencies:
```json
{
  "dependencies": {
    "@fontsource-variable/inter": "^5.2.5",
    "@fontsource-variable/jetbrains-mono": "^5.2.6",
    "@fontsource-variable/outfit": "^5.2.5"
  }
}
```

#### Code Modifications:
1. In `src/dashboard-client/src/main.tsx`:
```typescript
import '@fontsource-variable/outfit';
import '@fontsource-variable/inter';
import '@fontsource-variable/jetbrains-mono';
```
2. In `src/dashboard-client/index.html`:
Remove lines 12–13 (`<link rel="preconnect" href="https://fonts.googleapis.com">`, `<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>`).
3. Verification: Inspect network panel during `vite build && vite preview` to ensure zero font requests to Google CDN.

---

### WP-02: ARIA Label Standardization & WCAG 2.1 AA — P0

#### Locale Keys Addition (`src/locales/{en,tr}/common.json`):
```json
"aria": {
  "brandHome": "Medici Ana Sayfa",
  "mainNav": "Ana Menü",
  "logout": "Oturumu Kapat",
  "rebalancingSignals": "Portföy Dengeleme Sinyalleri",
  "marketOpportunities": "Piyasa Fırsat Sinyalleri",
  "assetAllocation": "Varlık Dağılım Grafiği",
  "equityCurveChart": "Portföy Özkaynak Eğrisi Grafiği",
  "drawdownChart": "Sualtı Kayıp Oranı Grafiği",
  "timeframeGroup": "Zaman Aralığı Seçici",
  "viewKapDisclosure": "{{stockCode}} KAP Bildirimini Görüntüle",
  "viewDetails": "{{code}} Detaylarını İncele",
  "searchMarket": "Piyasa Verisi Ara",
  "marketList": "Piyasa Veri Listesi",
  "tradeHistoryList": "Gerçekleşen Emir Listesi",
  "togglePassword": "Şifre Görünürlüğünü Değiştir",
  "closeModal": "Pencereyi Kapat",
  "killSwitchTrigger": "Acil Durum Devre Kesiciyi Aç",
  "agentTrigger": "AI Finansal Danışmanı Aç",
  "explainWidget": "{{name}} Hakkında AI Analizi Al"
}
```

#### Component Replacements:
- `KapDisclosures.tsx`: `aria-label={t('common:aria.viewKapDisclosure', { stockCode: kap.stock_code })}`
- `ActiveSignals.tsx`: `aria-label={t('common:aria.rebalancingSignals')}`
- `PriceHistoryChart.tsx`: `aria-label={t('common:aria.timeframeGroup')}`
- `MarketOverview.tsx`: `aria-label={t('common:aria.searchMarket')}`
- `TradeHistoryTable.tsx`: `aria-label={t('common:aria.tradeHistoryList')}`
- `Modal.tsx`: `aria-label={t('common:aria.closeModal')}`

---

### WP-03: Core Component i18n Wiring — P1

Wire `useTranslation(['common', 'portfolio'])` across:
1. `HoldingsTable.tsx`: Headers (Varlık, Tip, Valör, Miktar, Son Fiyat, Kar/Zarar, Aksiyonlar), Mobile disclosure cards, Empty states.
2. `MarketOverview.tsx`: Category tabs (BIST Hisseleri, TEFAS Fonları, Döviz/Emtia, Halka Arzlar), Search input placeholder.
3. `ActiveSignals.tsx`: Signal headers, confidence ratings, action triggers.
4. `KapDisclosures.tsx`: Card title, empty state, sentiment tags.
5. `TradeHistoryTable.tsx`: Card title, column headers, pagination toggles.
6. 10 Modals (`BalanceModal`, `TradeModal`, `KapDetailModal`, etc.): Titles, input labels, confirmation slider labels.

#### Domain Jargon Glossing Convention:
- In `tr/portfolio.json`: `"valor": "Valör (T+{{count}})"`, `"stopaj": "Stopaj (%{{rate}})"`
- In `en/portfolio.json`: `"valor": "Value Date (Valör T+{{count}})"`, `"stopaj": "Withholding Tax (Stopaj %{{rate}})"`

---

### WP-04: Cryptographic CSP Nonce Middleware — P1

#### Backend Implementation (`src/dashboard/middleware/security_headers.py`):
```python
import os
import secrets
from collections.abc import Callable
from typing import Any
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

def build_csp_header(nonce: str | None = None) -> str:
    env = os.environ.get("ENVIRONMENT", "").lower()
    is_dev = env in ("development", "dev", "local") or os.environ.get("VITE_DEV_MODE") == "true"

    connect_sources = ["'self'", "https://*.sentry.io", "https://api.medici.investments"]
    if is_dev:
        connect_sources.extend(["ws://localhost:*", "ws://127.0.0.1:*", "http://localhost:*", "http://127.0.0.1:*"])

    script_src = (
        f"'self' 'nonce-{nonce}' https://browser.sentry-cdn.com"
        if nonce
        else "'self' 'unsafe-inline' https://browser.sentry-cdn.com"
    )

    directives = [
        "default-src 'self'",
        script_src,
        "style-src 'self' 'unsafe-inline'",  # Retained for Tailwind v4 / Radix / Framer Motion
        "font-src 'self' data:",             # Self-hosted fonts; Google Fonts CDN removed
        "img-src 'self' data: https:",
        f"connect-src {' '.join(connect_sources)}",
        "frame-ancestors 'none'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "report-uri https://o0.ingest.sentry.io/api/000000/security/?sentry_key=000000",
    ]
    return "; ".join(directives)

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Any]) -> Response:
        nonce = secrets.token_urlsafe(16)
        request.state.csp_nonce = nonce

        response: Response = await call_next(request)
        response.headers["Content-Security-Policy"] = build_csp_header(nonce)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
        return response
```

---

### WP-05: Dashboard Widget Unit Test Suites — P1

Create 4 new test files under `src/dashboard-client/src/components/dashboard/__tests__/`:

1. **`TradeHistoryTable.test.tsx`**:
   - Tests 4-state lifecycle: Loading skeleton with `aria-busy`, Error fallback with retry click, Empty state with "İşlem Geçmişi Yok", and Data rendering.
   - Tests pagination toggle: renders 5 trades initially; clicking "Tümünü Gör" expands to full array.
   - Tests mobile responsive view (`role="listitem"` card layout vs desktop table).
2. **`KapDisclosures.test.tsx`**:
   - Tests rendering of company code, publish date, and subject.
   - Tests sentiment variant badges (`POSITIVE` -> `success`, `NEGATIVE` -> `danger`).
   - Tests keyboard accessibility: pressing Enter/Space invokes `onKapClick`.
   - Tests empty and loading skeleton states.
3. **`ValorTimeline.test.tsx`**:
   - Tests rendering of settlement items ($T+1$, $T+2$) with settled vs unsettled receivables.
   - Tests empty return when no timeline data exists.
   - Tests TanStack Query mocked data retrieval.
4. **`PriceHistoryChart.test.tsx`**:
   - Tests timeframe buttons (`1W`, `1M`, `3M`, `1Y`, `ALL`). Clicking triggers `setTimeframe`.
   - Tests Chart.js canvas integration with `useChartTheme`.

---

### WP-06: Developer Environment Configuration (`.env.example`) — P1

Create `src/dashboard-client/.env.example`:
```bash
# Medici Dashboard Client — Environment Variables Reference

# Backend API proxy target (default: http://127.0.0.1:8000)
VITE_API_PROXY_TARGET=http://127.0.0.1:8000

# Sentry Error Monitoring DSN (optional in local dev)
VITE_SENTRY_DSN=https://examplePublicKey@o0.ingest.sentry.io/0

# Optional mock data override
VITE_ENABLE_MOCK_API=false

# Application Environment (development | staging | production)
VITE_ENV=development
```

---

### WP-07: Architectural Boundary Enforcement (`dependency-cruiser`) — P2

#### Config (`src/dashboard-client/.dependency-cruiser.cjs`):
```javascript
module.exports = {
  forbidden: [
    {
      name: 'no-ui-importing-domains',
      comment: 'UI primitives must be domain-agnostic and cannot import widgets or modals.',
      severity: 'error',
      from: { path: '^src/components/ui' },
      to: { path: '^src/components/(dashboard|backtest|modals|strategies|agent)' },
    },
    {
      name: 'no-stores-importing-hooks',
      comment: 'Stores must not depend on React hooks or query pipelines.',
      severity: 'error',
      from: { path: '^src/stores' },
      to: { path: '^src/hooks' },
    },
    {
      name: 'no-circular-dependencies',
      comment: 'Circular module dependencies are strictly prohibited.',
      severity: 'error',
      from: { path: '^src' },
      to: { circular: true },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    tsConfig: { fileName: './tsconfig.json' },
  },
};
```

#### Scripts Integration:
Add `"lint:deps": "depcruise --config .dependency-cruiser.cjs src"` to `package.json` and inject into `"validate"` pipeline.

---

### WP-08: DevTools Integration — P2

1. **TanStack Query Devtools (`src/dashboard-client/src/main.tsx`)**:
```tsx
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';

// Inside QueryClientProvider:
{import.meta.env.DEV && <ReactQueryDevtools initialIsOpen={false} />}
```
2. **Zustand DevTools (`src/stores/useAuthStore.ts` & `useModalStore.ts`)**:
```typescript
import { devtools } from 'zustand/middleware';

export const useAuthStore = create<AuthState>()(
  devtools(
    (set) => ({ ... }),
    { name: 'AuthStore', enabled: Boolean(import.meta.env.DEV) }
  )
);
```

---

### WP-09: Contextual Agentic Triggers — P2

#### Layout Integration (`src/components/layout/Layout.tsx`):
```tsx
<AgentChatDrawer
  isOpen={activeModal === 'agent'}
  onClose={closeModal}
  contextTicker={modalData?.contextTicker}
  initialPrompt={modalData?.initialPrompt}
/>
```

#### Trigger Button Primitive in Widgets:
In `ActiveSignals.tsx`, `PortfolioOverview.tsx`, and `HoldingsTable.tsx`:
```tsx
<Button
  variant="ghost"
  size="sm"
  className="text-primary hover:bg-primary/10 h-7 gap-1.5 px-2 text-xs"
  aria-label={t('common:aria.explainWidget', { name: signal.asset_code })}
  onClick={() =>
    openModal('agent', {
      contextTicker: signal.asset_code,
      initialPrompt: `${signal.asset_code} için üretilen ${signal.action} sinyalinin teknik gerekçesini ve risk parametrelerini analiz et.`,
    })
  }
>
  <Sparkles className="h-3.5 w-3.5" />
  <span className="hidden sm:inline">Analiz Et</span>
</Button>
```

---

### WP-10: Mobile PWA Bridge (`vite-plugin-pwa`) — P2

Install `vite-plugin-pwa: ^1.2.0` and configure in `vite.config.js`:
- `registerType: 'autoUpdate'`
- Manifest with `name: 'Medici — Institutional Investment Platform'`, `short_name: 'Medici'`
- `theme_color: '#0A0E17'`, `background_color: '#0A0E17'`, `display: 'standalone'`
- Service worker caches local fonts, entry JS, and vendor chunks for offline resilience.

---

## 4. Test Seams & Acceptance Verification

```mermaid
%%{init: {'theme': 'dark'}}%%
sequenceDiagram
    participant CI as CI Pipeline (validate:full)
    participant DepCruise as dependency-cruiser
    participant OxLint as oxlint / tsc
    participant Vitest as vitest (Coverage 80/70)
    participant Playwright as playwright (9 E2E specs)
    participant SizeLimit as size-limit (6 chunks)

    CI->>OxLint: Typecheck & Lint
    CI->>DepCruise: Verify Acyclic Layer Boundaries
    CI->>Vitest: Execute 56 Unit Test Suites (4 new widgets)
    CI->>SizeLimit: Assert Vendor Chunk Budgets
    CI->>Playwright: Run Axe WCAG 2.1 AA & Security Headers
    Note over CI: All Quality Gates Pass -> Deployment Approved
```

### Automated Acceptance Assertions:
1. **Font Self-Hosting:** `curl -I http://localhost:5173/` contains 0 Google Fonts assets.
2. **WCAG 2.1 AA:** `npx playwright test e2e/a11y.spec.ts` passes with 0 violations in both TR and EN.
3. **Security Headers:** `npx playwright test e2e/security-headers.spec.ts` verifies `Content-Security-Policy` contains `nonce-` and lacks `script-src 'unsafe-inline'`.
4. **Coverage Standard:** `npm run test:coverage` reports:
   - Lines: $\ge 80\%$
   - Statements: $\ge 80\%$
   - Functions: $\ge 80\%$
   - Branches: $\ge 70\%$
5. **Architectural Guard:** `npm run lint:deps` reports 0 boundary violations.

---

## 5. Migration & Deployment Plan

The remediation will execute in three sequential phases:

- **Phase 1 (Sprint 1 / P0):** Font loading fix (`@fontsource`), `index.html` cleanup, and ARIA label dictionary extraction and component standardization.
- **Phase 2 (Sprint 1-2 / P1):** i18n wiring of 5 widgets and 10 modals, 4 dashboard widget unit test files, FastAPI CSP nonce generator, and `.env.example`.
- **Phase 3 (Sprint 2-3 / P2):** `dependency-cruiser` boundary linter, DevTools integration, contextual AI widget triggers, and PWA configuration.

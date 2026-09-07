# Engineering Specification: Frontend Audit Remediation, Mobile Native & Agentic UI Architecture

**Document Version**: 1.0.0  
**Status**: Ready for Implementation  
**Related ADRs**: [ADR 0030](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0030-frontend-audit-remediation-architecture.md), [ADR 0001](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0001-security-hardening-and-multi-user-iam.md), [ADR 0015](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0015-design-token-invariance-and-primitive-alignment.md), [ADR 0026](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0026-fintech-ergonomics-and-emergency-safety-architecture.md), [ADR 0027](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0027-widget-fault-domains-and-reverse-trial-conversion.md), [ADR 0028](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0028-financial-charting-engine-and-battery-aware-telemetry.md), [ADR 0029](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0029-mobile-first-regression-testing-and-viewport-invariance.md)  
**Date**: 2026-09-08  

---

## 1. Technical Problem Statement

A rigorous 14-dimension frontend audit across [`src/dashboard-client/`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/dashboard-client/) and backend integration endpoints revealed critical regulatory vulnerabilities, performance blind spots, and architecture ceilings:

1. **Authentication Token Storage & XSS Attack Surface (P0 Security Risk)**:
   - Auth tokens are persisted directly in browser `localStorage` (`src/stores/useAuthStore.ts`), violating BDDK/SPK security baselines and OWASP Top 10 guidelines. If an attacker exploits any HTML injection seam (such as un-sanitized raw KAP disclosure snippets in `KapDetailModal.tsx`), tokens can be trivially exfiltrated.
   - The platform lacks **HttpOnly Session Invariance**, relying solely on client-side token headers.

2. **Absence of Content Security Policy (CSP) Defense-in-Depth (P0 Security Risk)**:
   - Neither the FastAPI backend (`src/dashboard/`) nor Vite injects a `Content-Security-Policy` header. Without strict directives (`default-src 'self'`, `frame-ancestors 'none'`, `script-src 'self'`), client browsers cannot prevent malicious script injection or clickjacking if DOMPurify sanitization fails.

3. **Vendor Bundle Bloat & Render Inefficiencies (P0 Performance Risk)**:
   - The production build aggregates monolithic vendor dependencies without explicit chunk boundaries (`manualChunks`). High-weight libraries (`lightweight-charts` ~200KB, `chart.js`, `framer-motion`) pollute the critical entry path.
   - The client has 0 `useCallback` and 0 `React.memo` invocations. While React 19 provides architectural foundations, the lack of the **Auto-Memoization Compiler** (`babel-plugin-react-compiler`) results in cascade re-renders across dashboard widgets during high-frequency tick updates.

4. **Zero Production Error Observability (P1 Resilience Risk)**:
   - Unhandled runtime errors in financial math or SVG/Canvas chart layouts fail silently or crash into localized boundaries without telemetry logging. Developers have zero visibility into customer-facing production errors.

5. **Internationalization & Screen Reader Inconsistency (P1 Compliance Risk)**:
   - All UI copy is hardcoded in Turkish, mixed arbitrarily with English domain words. Crucially, ARIA labels oscillate between English (`aria-label="Portfolio Rebalancing Signals"`) and Turkish (`aria-label="Piyasa verisi ara"`), creating a confusing experience for screen readers and failing WCAG 2.1 AA Language of Parts standards.

6. **Test Coverage Threshold Below Financial Industry Standard (P1 Quality Risk)**:
   - Vitest coverage gates sit at 70% lines/statements/functions and 60% branches. 8 out of 10 modals lack unit/integration test suites, and Storybook documentation covers only 35% of primitives (6/17 components).

7. **Monolithic Architecture Ceilings for Mobile Native & Agentic AI (P2 Expansion Gap)**:
   - The platform lacks an official React Native mobile target despite Turkey's retail investor demographic being overwhelmingly mobile-first.
   - There is no streaming AI infrastructure (Server-Sent Events) or interactive tool-use interface for conversational portfolio inspection.

---

## 2. Proposed Architecture Changes

The remediation transitions the repository into a high-performance, secure monorepo leveraging Turborepo, pnpm workspaces, and dedicated shared packages.

### Monorepo & Directory Structure

```
investment/
├── package.json                                    # [MODIFY] pnpm monorepo root config
├── pnpm-workspace.yaml                             # [NEW] Workspace definitions (packages/*, apps/*)
├── turbo.json                                      # [NEW] Turborepo task pipeline & caching
├── packages/
│   ├── shared/                                     # [NEW] Portable shared core (@medici/shared)
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   └── src/
│   │       ├── types/                              # Domain interfaces & API response shapes
│   │       ├── schemas/                            # Zod schemas (auth, orders, backtest, chat)
│   │       ├── stores/                             # Zustand headless stores (useAuthStore, useModalStore)
│   │       ├── hooks/                              # TanStack Query custom hooks
│   │       ├── services/                           # Axios API client with CSRF & cookie transport
│   │       └── lib/                                # formatters.ts, chartTheme.ts, math.ts
│   └── mobile/                                     # [NEW] Expo React Native Application (@medici/mobile)
│       ├── package.json
│       ├── app.json
│       ├── App.tsx
│       ├── tailwind.config.js                      # NativeWind 4 configuration
│       └── src/
│           ├── navigation/                         # React Navigation 7 bottom tabs & stack
│           ├── components/                         # Native mobile cards, BottomTabBar, SlideToConfirm
│           └── screens/                            # Portfolio, Signals, Backtest, Strategies
├── apps/
│   ├── web/                                        # [MOVED/MODIFY] Renamed from src/dashboard-client/
│   │   ├── package.json
│   │   ├── vite.config.ts                          # [MODIFY] React Compiler, manualChunks, Sentry plugin
│   │   ├── .size-limit.json                        # [NEW] Bundle Size Budget Gate
│   │   └── src/
│   │       ├── locales/                            # [NEW] react-i18next namespaced JSON dictionaries
│   │       │   ├── tr/                             # tr/common.json, tr/portfolio.json, etc.
│   │       │   └── en/                             # en/common.json, en/portfolio.json, etc.
│   │       ├── components/
│   │       │   └── agent/                          # [NEW] Vercel AI SDK chat & tool visualization
│   │       │       ├── AgentChatDrawer.tsx
│   │       │       ├── ToolExecutionCard.tsx
│   │       │       └── AgentConfirmationModal.tsx
│   │       └── instrumentation.ts                  # [NEW] Sentry initialization
└── src/
    └── dashboard/                                  # [MODIFY] FastAPI backend endpoints & middleware
        ├── middleware/
        │   └── security_headers.py                 # [NEW] CSP, HSTS, X-Frame-Options middleware
        ├── routes/
        │   ├── auth.py                             # [MODIFY] Set-Cookie HttpOnly session handlers
        │   └── agent.py                            # [NEW] SSE streaming endpoint for Vercel AI SDK
        └── main.py                                 # [MODIFY] Attach security middleware & agent router
```

---

## 3. Interface Definitions

### 3.1 Backend Security & Authentication (FastAPI)

#### CSP & Security Headers Middleware (`src/dashboard/middleware/security_headers.py`)
Enforces strict defense-in-depth headers on all API and static responses:

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        
        # CSP Directive Configuration
        csp_directives = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' https://browser.sentry-cdn.com",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
            "font-src 'self' https://fonts.gstatic.com data:",
            "img-src 'self' data: https:",
            "connect-src 'self' https://*.sentry.io https://api.medici.investments",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
        
        response.headers["Content-Security-Policy"] = "; ".join(csp_directives)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
        return response
```

#### HttpOnly Cookie Session Management (`src/dashboard/routes/auth.py`)
Transitions token transmission from JSON response bodies to secure cookies:

```python
from fastapi import APIRouter, Response, HTTPException, Depends, status
from pydantic import BaseModel

router = APIRouter(prefix="/api/auth", tags=["auth"])

class LoginRequest(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    tier: str

@router.post("/login", response_model=UserResponse)
async def login(credentials: LoginRequest, response: Response):
    user, access_token = await authenticate_user(credentials.username, credentials.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    # Issue HttpOnly Session Cookie
    response.set_cookie(
        key="medici_session",
        value=access_token,
        httponly=True,
        secure=True,          # Enforced over HTTPS
        samesite="strict",     # Protects against CSRF
        max_age=86400 * 7,    # 7-day rolling window
        path="/",
    )
    return user

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(key="medici_session", path="/", httponly=True, secure=True, samesite="strict")
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(user: User = Depends(get_authenticated_user)):
    return user
```

---

### 3.2 Agentic Chat Streaming API (FastAPI & Vercel AI SDK)

#### Agent SSE Route (`src/dashboard/routes/agent.py`)
Streams tokenized LLM completions, tool call progress notifications, and structured trade suggestions formatted for the Vercel AI SDK protocol:

```python
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter(prefix="/api/agent", tags=["agent"])

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    context_ticker: str | None = None

@router.post("/chat")
async def chat_streaming(request: ChatRequest, user: User = Depends(get_authenticated_user)):
    """
    Streams Server-Sent Events conforming to Vercel AI SDK protocol:
    0:"text chunk"
    2:[{"toolCallId":"...","toolName":"...","args":{...}}]
    d:{"finishReason":"stop"}
    """
    generator = run_agent_workflow(
        messages=request.messages,
        user=user,
        context_ticker=request.context_ticker
    )
    return StreamingResponse(generator, media_type="text/plain; charset=utf-8")
```

#### Client Agent Component Interface (`apps/web/src/components/agent/AgentChatDrawer.tsx`)
```typescript
import React from 'react';
import { useChat } from 'ai/react';
import { SlideToConfirm } from '@medici/shared/components/ui/SlideToConfirm';

export interface ProposedAction {
  id: string;
  type: 'ORDER_BUY' | 'ORDER_SELL' | 'STRATEGY_KILL';
  ticker: string;
  quantity?: number;
  price?: number;
  reason: string;
}

export const AgentChatDrawer: React.FC<{ isOpen: boolean; onClose: () => void }> = ({
  isOpen,
  onClose,
}) => {
  const { messages, input, handleInputChange, handleSubmit, isLoading } = useChat({
    api: '/api/agent/chat',
    headers: { 'X-CSRF-Token': getCsrfToken() },
  });

  return (
    <div role="dialog" aria-label="Yapay Zekâ Portföy Danışmanı">
      {/* Messages List & Streaming Tool Invocations */}
    </div>
  );
};
```

---

### 3.3 Internationalization & Translations (`apps/web/src/locales/`)

#### Locale Store & Resource Registration (`apps/web/src/lib/i18n.ts`)
```typescript
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

import trCommon from '../locales/tr/common.json';
import trPortfolio from '../locales/tr/portfolio.json';
import trBacktest from '../locales/tr/backtest.json';

import enCommon from '../locales/en/common.json';
import enPortfolio from '../locales/en/portfolio.json';
import enBacktest from '../locales/en/backtest.json';

export const defaultNS = 'common';
export const resources = {
  tr: { common: trCommon, portfolio: trPortfolio, backtest: trBacktest },
  en: { common: enCommon, portfolio: enPortfolio, backtest: enBacktest },
} as const;

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    fallbackLng: 'tr',
    defaultNS,
    resources,
    interpolation: { escapeValue: false },
  });

export default i18n;
```

---

### 3.4 Vite Build Configuration with React Compiler & Vendor Chunking

#### `apps/web/vite.config.ts`
```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { sentryVitePlugin } from '@sentry/vite-plugin';

export default defineConfig({
  plugins: [
    react({
      babel: {
        plugins: [['babel-plugin-react-compiler', { target: '19' }]],
      },
    }),
    tailwindcss(),
    sentryVitePlugin({
      org: process.env.SENTRY_ORG,
      project: process.env.SENTRY_PROJECT,
      authToken: process.env.SENTRY_AUTH_TOKEN,
      disable: process.env.NODE_ENV !== 'production',
    }),
  ],
  build: {
    sourcemap: true,
    rollupOptions: {
      output: {
        manualChunks: {
          'vendor-charts': ['lightweight-charts', 'chart.js', 'react-chartjs-2'],
          'vendor-motion': ['framer-motion'],
          'vendor-forms': ['react-hook-form', '@hookform/resolvers', 'zod'],
          'vendor-query': ['@tanstack/react-query', '@tanstack/react-query-persist-client'],
          'vendor-radix': ['@radix-ui/react-dialog', '@radix-ui/react-tabs'],
        },
      },
    },
  },
});
```

#### Bundle Size Budget Definition (`apps/web/.size-limit.json`)
```json
[
  {
    "name": "Initial Entry Bundle",
    "path": "dist/assets/index-*.js",
    "limit": "150 KB"
  },
  {
    "name": "Chart Engine Vendor",
    "path": "dist/assets/vendor-charts-*.js",
    "limit": "220 KB"
  },
  {
    "name": "Animation Vendor",
    "path": "dist/assets/vendor-motion-*.js",
    "limit": "40 KB"
  }
]
```

---

## 4. Test Seams and Acceptance Criteria

### 4.1 Vitest & Quality Thresholds

- **Coverage Gates in `vitest.config.ts`**:
  - `lines`: **80%** (up from 70%)
  - `statements`: **80%** (up from 70%)
  - `functions`: **80%** (up from 70%)
  - `branches`: **70%** (up from 60%)

- **Modal Test Expansion** (Implement 8 new unit/integration test suites in `src/components/modals/__tests__/`):
  1. `TradeModal.test.tsx` (validation, order calculation, lot sizes)
  2. `KapDetailModal.test.tsx` (sanitization check, DOMPurify verification)
  3. `CurrencyDetailModal.test.tsx` (time-series calculation, display formatting)
  4. `EquityDetailModal.test.tsx` (asset taxonomy display, precision verification)
  5. `FundDetailModal.test.tsx` (TEFAS forward NAV settlement lag notice)
  6. `IPODetailModal.test.tsx` (lifecycle states, allocation display)
  7. `SettingsModal.test.tsx` (language switch, theme configuration)
  8. `EmergencyHaltModal.test.tsx` (SlideToConfirm integration)

- **Storybook Story Coverage Expansion**:
  - Increase stories from 6 to 17 files in `src/stories/`, achieving 100% coverage of all atomic UI primitives.

### 4.2 Automated Playwright E2E Verification

Create new E2E verification suites:
1. `e2e/security-headers.spec.ts`:
   - Inspect response headers for `Content-Security-Policy`, `X-Frame-Options: DENY`, `Strict-Transport-Security`.
   - Assert browser blocks script injection attempts and frames.
2. `e2e/auth-cookies.spec.ts`:
   - Assert `/login` sets `medici_session` cookie with flags `HttpOnly=true; Secure=true; SameSite=Strict`.
   - Assert `localStorage.getItem('medici_token')` is `null`.
   - Assert logout removes session cookie and redirects unauthenticated routes.
3. `e2e/agent-chat.spec.ts`:
   - Send natural language query ("THYAO hissesini analiz et").
   - Assert streaming assistant tokens render in real time.
   - Assert tool-call badge ("Teknik Analiz Motoru Çalışıyor") is displayed during execution.
   - Assert high-impact action outputs trigger SlideToConfirm before order routing.
4. `e2e/i18n.spec.ts`:
   - Toggle language from Turkish to English in settings.
   - Assert all navigation, buttons, and ARIA labels switch languages with zero untranslated fallback keys (`missingKey`).

---

## 5. Migration Plan

The implementation executes across 3 sequential phases:

```mermaid
graph TD
    subgraph Phase 0: Security & Performance
        A1[FastAPI CSP & Security Headers Middleware] --> A2[HttpOnly Cookie Auth Migration]
        A2 --> A3[Vite Manual Chunks & React Compiler]
        A3 --> A4[Size-Limit CI Budget Gate]
    end

    subgraph Phase 1: Quality & Monorepo Foundation
        B1[Sentry Frontend Telemetry Setup] --> B2[Coverage Bump to 80/70 & 8 Modal Tests]
        B2 --> B3[pnpm + Turborepo Monorepo Restructure]
        B3 --> B4[Extract packages/shared Core]
        B4 --> B5[react-i18next Full String Extraction]
    end

    subgraph Phase 2: Native Mobile & Agentic UI
        C1[FastAPI /api/agent/chat SSE Endpoint] --> C2[Vercel AI SDK Integration & Drawer UI]
        C2 --> C3[Bootstrap Expo React Native Mobile App]
        C3 --> C4[Consume @medici/shared in Mobile]
    end

    Phase 0 --> Phase 1
    Phase 1 --> Phase 2
```

### Database Schema Compatibility
- The auth table and user models require **no breaking changes**.
- Access tokens generated via `src/core/security.py` remain valid JWTs; only their transmission channel changes from HTTP authorization headers to signed, encrypted HttpOnly cookies.

---

## 6. Dependency Analysis

### Internal Module Dependencies
- `src/dashboard/` (FastAPI): Requires addition of `SecurityHeadersMiddleware`, updated `auth.py` cookie serialization, and new `agent.py` SSE router.
- `src/signals/` & `src/portfolio/`: Invoked by `agent.py` tool handlers to retrieve live quantitative indicators and portfolio weights.
- `apps/web/`: Migrates imports from local stores/services to `@medici/shared`.

### External Dependency Changes

#### Web App (`apps/web/package.json`)
- Add:
  - `@sentry/react`: `^8.0.0`
  - `@sentry/vite-plugin`: `^2.0.0`
  - `ai`: `^3.0.0` (Vercel AI SDK core)
  - `@ai-sdk/react`: `^0.0.40`
  - `i18next`: `^24.0.0`
  - `react-i18next`: `^15.0.0`
  - `i18next-browser-languagedetector`: `^8.0.0`
  - `babel-plugin-react-compiler`: `^19.0.0`
  - `size-limit`: `^11.0.0`
  - `@size-limit/preset-app`: `^11.0.0`

#### Root Workspace (`package.json`)
- Add:
  - `turbo`: `^2.0.0`
  - `pnpm`: `>=9.0.0`

#### Mobile App (`packages/mobile/package.json`)
- Add:
  - `expo`: `~53.0.0`
  - `react-native`: `0.76.*`
  - `nativewind`: `^4.0.1`
  - `@react-navigation/native`: `^7.0.0`
  - `@react-navigation/bottom-tabs`: `^7.0.0`
  - `react-native-reanimated`: `~3.16.0`
  - `react-native-gesture-handler`: `~2.20.0`
  - `react-native-wagmi-charts`: `^2.3.0`
  - `expo-secure-store`: `~14.0.0`
  - `expo-local-authentication`: `~15.0.0`

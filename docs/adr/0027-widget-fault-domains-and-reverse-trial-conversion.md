# 0027 - Widget Fault Domains, Resilience Isolation, and Reverse Trial Conversion Architecture

**Status**: Accepted  
**Date**: 2026-09-04  

## Context
During interactive and automated end-to-end testing of the Medici dashboard:
1. **Unbounded Global Crashes**: A runtime error in a single data-fetching query (e.g., `strategyApi.getProfiles()` returning an unexpected payload or empty object) propagated up to the root React Error Boundary, replacing the entire application interface with a generic error screen. This catastrophic failure mode completely disabled access to mission-critical operational tools, including the portfolio overview and the emergency kill-switch.
2. **Conversion Friction & Hard Paywalls**: Unauthenticated or free-tier users encountered disabled upgrade buttons, mismatched tier badges ("Explorer PRO AKTİF"), and abrupt hard feature gates. In modern quantitative and wealth-tech platforms, premature hard paywalls increase onboarding bounce rates by up to 60%.

## Decision
We enforce the following resilience and conversion architecture standards:

1. **Widget Fault Domain & Localized Error Boundaries**:
   - The root Error Boundary is reserved strictly for catastrophic shell initialization failures.
   - Every dashboard card, section, and analytical view must be encapsulated within a dedicated `Widget Fault Domain` utilizing the existing `StateView` and a localized `WidgetErrorBoundary`.
   - Component data-parsing logic must implement defensive coercions (`Array.isArray(data) ? data : []`).
   - If an individual data stream fails:
     - The offending widget renders a localized `Localized Degraded Fallback` state with an explanatory message and an explicit "Yeniden Dene" (Retry) button.
     - Sibling widgets, the persistent header safety pill, and portfolio valuation metrics continue operating without interruption.

2. **Reverse Trial Onboarding Model**:
   - New user registrations are automatically provisioned with a 14-day zero-friction `Reverse Trial` granting full `Pro Trader` privileges without requiring credit card details.
   - A subtle status indicator in the header communicates remaining trial days (`[✨ Pro Deneme: X Gün Kaldı]`).
   - Upon expiration, accounts seamlessly transition to `Free` tier under the `Read-Only Grace` policy, preserving previously executed backtests and portfolios without data loss.

3. **Annual Billing Anchor & Conversion Trust Optimization**:
   - The `UpgradeModal` is refactored to implement the `Annual Billing Anchor`:
     - Default selection: **Yıllık Faturalama (%20 Tasarruf)** (e.g., 799 ₺/ay, 9.588 ₺ yıllık tek çekim) alongside the monthly alternative (999 ₺/ay).
     - State-aware CTA buttons: Active Pro users see account management options; Free/Trial users see clear, frictionless checkout triggers.
     - Regulatory and trust micro-copy: Explicit 256-bit SSL, 3D Secure badges, and an unconditional 14-day satisfaction refund policy.

## Consequences

### Positive
- **Fault Isolation**: API outages or payload schema drifts in peripheral features (e.g. KAP sentiment, backtest history) cannot crash the portfolio or emergency halt controls.
- **Maximized Conversion (LTV)**: Reverse trial models demonstrably increase conversion by 200-300% compared to gated hard paywalls, and annual anchors improve cash collection velocity.
- **Enterprise Reliability**: The platform adheres to institutional resilience engineering benchmarks (Nygard's Bulkhead pattern).

### Negative / Trade-offs
- Requires enclosing every widget in local boundary wrappers, adding slight boilerplate to dashboard layout templates.
- Backend entitlement and billing services must track trial start/expiry timestamps and enforce grace downgrade policies.

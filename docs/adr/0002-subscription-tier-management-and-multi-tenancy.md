# 0002 - Subscription Tier Management and Multi-Tenancy Architecture

**Status**: Accepted  
**Date**: 2026-08-17  

## Context

Following the security hardening baseline established in [ADR 0001](./0001-security-hardening-and-multi-user-iam.md), Medici requires a production-grade multi-user subscription and feature entitlement model. While live payment processing (e.g. Stripe, Iyzico) is deferred to a future milestone, the platform requires an interim pre-payment architecture capable of:
1. Distinguishing between `Free` (Explorer), `Pro` (Quant Trader), and `Admin` user tiers.
2. Managing user onboarding via a frictionless **Reverse Trial** (14 days of Pro access upon registration without credit card).
3. Declaratively enforcing feature gates (e.g. Walk-Forward analysis, Bayesian optimization, IMAP sync) and daily execution quotas (e.g. 5 backtests/day on Free vs. 50 on Pro).
4. Ensuring non-destructive data retention under **Read-Only Grace** if a user downgrades from Pro to Free.
5. Providing a mock checkout and promo redemption API surface (`PAYMENT_PROVIDER=mock`) that can be seamlessly swapped for live webhook providers later.

## Decision

We establish the following architectural standards:

### 1. Tier Entitlement Matrix & Capabilities
- **`Free` (Explorer)**:
  - 1 Portfolio, up to 10 holdings.
  - Core technical indicators (SMA, RSI, MACD, Bollinger Bands).
  - Max 5 backtest runs / day, max 2-year lookback window, grid search only.
  - Manual statement uploads (`.xlsx`, `.csv`, `.pdf`).
- **`Pro` (Quant Trader)**:
  - Up to 5 Portfolios, unlimited holdings.
  - Advanced Regime Detector, KAP LLM sentiment analysis, IPO scoring.
  - 50 backtest runs / day, full historical lookback (10+ years), Walk-Forward Analysis, Bayesian (Optuna) parameter optimization, Monte Carlo stress testing.
  - Automated IMAP email statement sync, email & webhook alerts, CSV trade exports.
- **`Admin` (Operator)**:
  - Unlimited access across all models, background workers, and system administration endpoints.

### 2. Reverse Trial & Lifecycle State Machine
- Registration automatically initializes the user with `tier="pro"`, `subscription_status="trialing"`, and `trial_ends_at = now() + 14 days`.
- Expiration is evaluated both lazily during request authentication and asynchronously via scheduled background worker tasks.
- When a trial lapses without renewal, the account transitions to `tier="free"`, `subscription_status="expired"`.

### 3. Read-Only Grace Policy on Downgrade
- Data is never pruned or corrupted upon downgrade.
- Portfolios exceeding the Free tier limit (portfolios #2 through #5) are transitioned to an archived `read_only` state: historical performance and holdings remain fully visible, while new trade execution and automated sync are paused until re-subscribing.

### 4. Declarative Entitlement Enforcement & Quotas
- Centralized `EntitlementManager` (`src/core/entitlements.py`) evaluates tier permissions and usage quotas via FastAPI dependency seams (`require_feature("bayesian_optimization")`, `require_quota("daily_backtests")`).
- Daily usage quotas are tracked via atomic Redis counters (`INCR`) with automatic midnight UTC expiration, falling back to a durable `user_daily_quotas` table in SQLite.
- Gated feature rejections return structured machine-readable `403 Forbidden` (`FEATURE_LOCKED`) or `429 Too Many Requests` (`TIER_QUOTA_EXCEEDED`) payloads with contextual upgrade links.

### 5. Mock Subscription & Promo Engine
- Provide `/api/subscription/status`, `/api/subscription/plans`, `/api/subscription/upgrade`, `/api/subscription/cancel`, and `/api/subscription/redeem` routes.
- When `PAYMENT_PROVIDER=mock`, upgrades activate immediately, simulating a successful checkout session.

## Consequences

### Positive
- Establishes a complete commercial SaaS foundation ready for monetization with zero architectural rewrites.
- Delivers a seamless user experience where Pro quant features are discoverable and actionable.
- Protects system compute resources (CPU-intensive Bayesian optimizations and backtests) with daily quotas.
- Fully preserves all historical financial records across subscription transitions.

### Trade-offs & Operational Requirements
- API routes must declare feature and quota dependencies.
- Frontend components must gracefully handle `FEATURE_LOCKED` payloads and render upgrade modals.

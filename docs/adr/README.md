# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) for the Medici project.

## Format

Each ADR is a markdown file named `NNNN-title.md` where:
- `NNNN` is a zero-padded sequential number
- `title` is a lowercase-hyphenated short description

## Template

```markdown
# NNNN - Title

**Status**: Proposed | Accepted | Deprecated | Superseded by [NNNN](./NNNN-title.md)
**Date**: YYYY-MM-DD

## Context
What is the issue that we're seeing that is motivating this decision?

## Decision
What is the change that we're proposing and/or doing?

## Consequences
What becomes easier or more difficult to do because of this change?
```

## Index

- [0001 - Security Hardening, Multi-User IAM, and Ingestion Boundaries](./0001-security-hardening-and-multi-user-iam.md)
- [0002 - Subscription Tier Management and Multi-Tenancy Architecture](./0002-subscription-tier-management-and-multi-tenancy.md)
- [0003 - Optimizer Persistence and Parameter Provenance](./0003-optimizer-persistence-and-parameter-provenance.md)
- [0004 - Backtest System Hardening — Industry Standards Compliance](./0004-backtest-system-hardening-industry-standards.md)
- [0005 - Dynamic Inflation Fetching and Macroeconomic Deflation](./0005-dynamic-inflation-fetching-and-cpi-deflation.md)
- [0006 - Backtest Data Hygiene and Execution Integrity](./0006-backtest-data-hygiene-and-execution-integrity.md)
- [0007 - Dynamic Statistical Bad Tick Filter](./0007-dynamic-statistical-bad-tick-filter.md)
- [0008 - Corporate Action Execution and Settlement Integrity](./0008-corporate-action-execution-and-settlement-integrity.md)
- [0009 - TEFAS Forward Pricing and Stop-Loss Gap Slippage](./0009-tefas-forward-pricing-and-stop-loss-gap-slippage.md)
- [0010 - Cash Overlay Attribution and Dynamic Sweep Indexing](./0010-cash-overlay-attribution-and-dynamic-sweep-indexing.md)
- [0011 - Frontend Performance Attribution and Auditability](./0011-frontend-performance-attribution-and-auditability.md)
- [0012 - Dynamic Universe Selection, Metadata-Driven Taxonomy, and Hierarchical Risk Parity (HRP)](./0012-dynamic-universe-selection-and-portfolio-weight-optimization.md)
- [0013 - Point-in-Time Signal Lifecycle, Expiration TTL, and Execution Parity](./0013-point-in-time-signal-lifecycle-and-execution-parity.md)
- [0014 - Trend-Gated Alpha, Convex Payoff Scaling & Asymmetric Lockouts](./0014-trend-gated-alpha-and-convex-payoff-scaling.md)
- [0015 - Design Token Invariance and Primitive Alignment](./0015-design-token-invariance-and-primitive-alignment.md)
- [0016 - Production Strategy Hydration, Tiered Cache Coherence & Model Provenance](./0016-production-strategy-hydration-and-model-provenance.md)



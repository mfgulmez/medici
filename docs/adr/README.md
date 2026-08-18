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


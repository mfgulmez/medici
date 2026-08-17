# 0001 - Security Hardening, Multi-User IAM, and Ingestion Boundaries

**Status**: Accepted  
**Date**: 2026-08-17  

## Context

A comprehensive vulnerability and zero-day threat analysis of the Medici Investment Platform revealed several critical security exposures:
1. **Authentication Bypass & Stubbed Multi-User**: `auth_login` in `src/dashboard/routes/auth.py` contained a logic flaw (`or password_input`) that accepted arbitrary passwords, and `auth_register` created valid authenticated sessions for any unauthenticated POST request.
2. **Missing CSRF Synchronization**: The FastAPI server enforced CSRF checks on mutating endpoints, but the React frontend client did not attach an `X-CSRF-Token` header.
3. **Stored/DOM XSS Risk**: KAP disclosure details rendered unsanitized raw HTML directly into the React DOM via `dangerouslySetInnerHTML`.
4. **Path Traversal Risk**: Backtest result file loading/deletion did not enforce canonical path boundaries or regex ID constraints.
5. **Insecure Ingestion & Export Parsing**: External XML confirmations used standard `xml.etree.ElementTree` without entity expansion limits, and CSV trade log exports lacked formula injection escaping (CWE-1236).

To support Medici's planned evolution toward a commercial multi-user financial SaaS platform while protecting sensitive quantitative strategies and bank connections, a clear architectural baseline is required.

## Decision

We establish the following architectural decisions:

### 1. Identity & Access Management (IAM) & Session Model
- **Multi-User Architecture**: The persistence layer will support persistent user records with role-based access control (`admin`, `trader`, `viewer`). Passwords must be hashed using slow memory-hard hashing (Argon2id / bcrypt).
- **Public Self-Registration**: Public self-registration paired with subscription tiers will be supported. During interim development, registration endpoints will be feature-flagged (`ALLOW_REGISTRATION=false`) until tenant isolation and billing tiers are complete.
- **Fail-Closed Security**: The system strictly fails closed. If authentication configuration (`DASHBOARD_PASSWORD` / user store) or critical database dependencies are uninitialized, the server denies unauthenticated access with `401 Unauthorized` or `503 Service Unavailable`.

### 2. Cookie & CSRF Architecture (Double-Submit Pattern)
- **Session Transport**: Session tokens are transported exclusively via `HttpOnly; Secure; SameSite=Strict; Path=/` cookies. JavaScript cannot access raw session credentials, preventing XSS-based token theft.
- **Double-Submit CSRF**: The server issues an anti-CSRF token in a non-HttpOnly cookie (`medici_csrf`). The frontend Axios client reads this cookie and attaches the `X-CSRF-Token` header on all mutating HTTP requests (`POST`, `PUT`, `PATCH`, `DELETE`). The backend verifies header equivalence before executing state-changing logic.

### 3. External Data Ingestion & Sanitization Pipeline
- **Raw Isolation**: All external feeds (KAP disclosures, bank statement attachments) are saved as immutable raw blobs in `data/raw/` (Data Lake).
- **Safe Parsers**: Replace standard `ElementTree` with `defusedxml` to neutralize XML entity expansion (Billion Laughs) and XXE. Enforce strict 10MB limits on uploaded files.
- **Dual-Layer HTML Sanitization**: Server-side parsing extracts and cleans plain text. Client-side rendering of rich disclosure text must use `DOMPurify.sanitize()` before passing to `dangerouslySetInnerHTML`.
- **CSV Export Sanitization**: Any spreadsheet cell starting with `=`, `+`, `-`, `@`, `\t`, or `\r` is escaped with a single quote prefix (`'`).

### 4. Filesystem & OS Boundary Isolation
- **Canonical Path Containment**: Backtest result operations must validate IDs against `^bt_[A-Za-z0-9_\-]+$` and assert `pathlib.Path(target).resolve().is_relative_to(base_dir)`.
- **Browser Automation Scope**: Live interactive bank scraping via Playwright/CDP is restricted to single-user local desk environments (`MEDICI_ENV=local`). Cloud/multi-tenant deployments rely on Open Banking APIs and statement file uploads. Ephemeral debugging ports and origin checks (`--remote-allow-origins`) are enforced.

## Consequences

### Positive
- Completely eliminates unauthenticated API takeover vulnerabilities.
- Protects financial analysts from XSS session hijacking and spreadsheet formula execution attacks.
- Establishes a clean, production-ready IAM foundation for multi-user and tiered subscription models.
- Prevents resource exhaustion from malicious XML payloads or path traversal attacks.

### Trade-offs & Operational Requirements
- The frontend client must maintain Axios interceptors for `X-CSRF-Token` synchronization.
- All development and test suites must mock or supply valid session credentials and CSRF tokens for mutating API calls.

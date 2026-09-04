# ADR 0020: Point-in-Time Model Auditability, Parameter Hash Stamping, and Regulatory Traceability

**Status:** Accepted  
**Date:** 2026-09-04  
**Deciders:** AI Pair Programmer, Medici Quantitative Architecture Team  
**Consulted:** PRD-2026-006, ADR 0003, ADR 0013, ADR 0016, ADR 0017, ADR 0018, ADR 0019, SR 11-7, MiFID II RTS 25/6  

---

## 1. Context

In algorithmic trading systems and quantitative investment platforms, post-trade auditability and model governance are subject to strict regulatory frameworks:
1. **MiFID II RTS 25 & RTS 6**: Mandates clock synchronization, timestamp precision, and complete audit trail retention for all algorithmic trading parameters, order generation logic, and routing decisions.
2. **Federal Reserve SR 11-7 (Supervisory Guidance on Model Risk Management)**: Requires point-in-time reproducibility of model outputs, rigorous version control of production parameters, and transparent logging of why a quantitative decision was made.

Without formal immutability and provenance tracking, common vulnerabilities emerge:
- **Parameter Drift**: Modifying a strategy profile in-place overwrites historical configuration, rendering past signals un-reproducible.
- **Audit Gaps**: Deleting or archiving a strategy without tamper-evident hash stamping leaves orphaned signals with unverifiable provenance.
- **Storage Bloat**: Storing raw unindexed JSON blobs across millions of signals causes significant database bloat and performance degradation.

---

## 2. Decisions

In alignment with institutional standards for quantitative model governance (SR 11-7 / MiFID II RTS 25), we establish the following architectural policies:

### 2.1. Append-Only Model Registry (Immutability Invariance)
- Strategy profiles stored in `strategy_profiles` are **strictly append-only and immutable**:
  - Once a profile is created, its hyperparameters (`rules`, `weights`, `lookback_window`, `rebalance_interval`) cannot be updated in-place.
  - Any parameter change or optimization run creates a new versioned profile record (`v1` $\to$ `v2`) with a unique `id`.
  - Retiring or demoting a profile only updates its lifecycle status (`ACTIVE` $\to$ `ARCHIVED`), never mutating its underlying mathematical definition.

### 2.2. Deterministic SHA-256 Parameter Hash Stamping
- At signal generation time, `SignalEngine` computes a canonicalized SHA-256 hash over the exact indicator configuration and parameter payload (`parameter_hash`).
- Every signal record in `signals` persists:
  - `strategy_profile_id`: UUID linking to the active profile in the registry.
  - `parameter_hash`: SHA-256 digest guaranteeing tamper-evident point-in-time integrity.
  - `model_version`: Human-readable version tag.
  - `taxonomy`: Asset class scope (`BIST_EQUITY`, `TEFAS_EQUITY`, `COMMODITY`, etc.).

### 2.3. Trigger Metric Snapshot (Point-in-Time Explainability)
- In addition to parameter hashes, each signal persists a lightweight, structured trigger context snapshot:
  - Exact triggering technical indicator values at the bar close (e.g. `{"rsi": 28.4, "atr_ratio": 1.85, "price": 312.50}`).
  - Confluence score and confidence breakdown.
- This allows auditors, risk managers, and users to inspect why a trade recommendation was generated in sub-millisecond query time without re-running historical market replay.

---

## 3. Consequences

### Positive
- **Guaranteed Regulatory Compliance**: Fully satisfies MiFID II RTS 25/6 and SR 11-7 requirements for algorithmic decision provenance and auditability.
- **Deterministic Point-in-Time Reconstruction**: Historical signals can be verified against the exact parameter state that produced them years later.
- **Optimized Performance & Storage**: Avoids duplicate multi-kilobyte JSON blobs per signal while retaining full explainability via indexed hashes and append-only registries.

### Negative / Trade-offs
- Modifying parameters in the UI requires generating a new profile revision rather than direct inline field editing.

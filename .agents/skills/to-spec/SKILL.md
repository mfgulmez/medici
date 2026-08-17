---
name: to-spec
description: Converts a Product Requirements Document (PRD) into a detailed engineering specification.
---
# To Spec Skill

This skill translates a Product Requirements Document (PRD) into a concrete engineering specification that developers and AI agents can build from.

## Process

1. Read the provided PRD or context to understand the requirements.
2. Create a new markdown file in `docs/specs/`. Name it appropriately (e.g., `docs/specs/feature-name-spec.md`).
3. Ensure the Spec contains the following sections:
   - **Technical Problem Statement**: Engineering formulation of the problem.
   - **Proposed Architecture Changes**: Detailed changes, referencing existing `src/` modules (e.g., `src/portfolio`, `src/market`, `src/dashboard-client`).
   - **Interface Definitions**: API routes (FastAPI endpoints), function signatures, and data models (Pydantic/SQLAlchemy).
   - **Test Seams and Acceptance Criteria**: How this will be tested (referencing `tests/unit`, `tests/integration`, `tests/chaos`, `tests/performance`).
   - **Migration Plan**: Required database schema changes and how they will be safely deployed.
   - **Dependency Analysis**: Impact on internal modules and external libraries.

4. Ensure alignment with Medici standards (`uv` package manager, coverage >68%, `ruff` formatting, `mypy` typing).
5. Present the specification to the user for review.

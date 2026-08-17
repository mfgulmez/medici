---
name: to-prd
description: Converts loose conversations and requirements into a structured Product Requirements Document (PRD).
---
# To PRD Skill

This skill converts unstructured discussions, ideas, and requirements into a formal Product Requirements Document (PRD).

## Process

1. Analyze the context of the conversation and extract all relevant product requirements.
2. Create a new markdown file in `docs/prds/`. Name it appropriately based on the feature (e.g., `docs/prds/feature-name-prd.md`).
3. Ensure the PRD contains the following sections:
   - **Problem Statement**: What problem are we solving?
   - **Goals and Non-goals**: What is in scope and explicitly out of scope?
   - **User Stories / Use Cases**: Who is using this and how?
   - **Acceptance Criteria**: How do we know the feature is complete and correct?
   - **Technical Constraints**: Must conform to Medici stack (Python 3.11, FastAPI, React/Vite).
   - **Dependencies**: Which existing Medici modules (`src/backtest`, `src/core`, etc.) are affected or required?
   - **Security Considerations**: How is financial data handled and protected?
   - **Performance Requirements**: Any latency, throughput, or scaling expectations.

4. Present the PRD to the user for review and refinement.

---
name: grill-with-docs
description: Socratic interview to stress-test a design while simultaneously updating domain glossary and architecture decision records (ADRs).
---
# Grill With Docs Skill

This skill runs the `grill-me` interview process while simultaneously documenting new domain terms and significant architectural decisions.

## Process

1. **The Interview**:
   - Run the Socratic interview process (asking questions one branch at a time, covering requirements, edge cases, error handling, performance, security, compatibility, and testing).
   
2. **Glossary Updates**:
   - During the interview, identify any new domain terms discussed.
   - Add these new terms and their definitions to `CONTEXT.md` in the project root.

3. **Architecture Decision Records (ADRs)**:
   - When significant architectural decisions emerge during the conversation, create an ADR in `docs/adr/`.
   - Use the format: `NNNN-title.md` (e.g., `0012-use-redis-for-caching.md`).
   - Include Context, Decision, and Consequences sections in the ADR.

4. **Summary**:
   - At the end of the session, provide a concise summary containing:
     - Decisions made.
     - New terms added to the domain glossary (`CONTEXT.md`).
     - ADRs created in `docs/adr/`.

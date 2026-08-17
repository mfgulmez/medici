---
name: handoff
description: Creates a structured handover document for session continuity so a fresh agent can pick up the work.
---
# Handoff Skill

This skill compacts the current conversation and session state into a handoff document for another agent to seamlessly continue the work.

## Process

1. Create a markdown handoff document in `docs/handoffs/`. Name it with the current date and a brief slug, e.g., `docs/handoffs/YYYY-MM-DD-feature-name.md`.
2. The handoff document MUST include the following sections:
   - **Summary**: What was accomplished in the current session.
   - **Key Decisions**: Major design or implementation choices made (reference any ADRs created).
   - **Files Changed**: List of files modified with brief descriptions of the changes.
   - **Outstanding Work / Next Steps**: Exactly what needs to be done next.
   - **Known Issues or Concerns**: Any bugs, edge cases, or potential problems left unresolved.
   - **Suggested Skills**: Name which skills the next agent should call (e.g., `grill-me`, `to-prd`).
   - **Relevant Domain Terms**: Key terms from `CONTEXT.md` relevant to this specific work.

3. Confirm with the user once the handoff document is created.

---
name: to-tickets
description: Breaks down an engineering specification into vertical-slice implementation tickets.
---
# To Tickets Skill

This skill breaks down an engineering specification into manageable, ordered, vertical-slice implementation tickets.

## Process

1. Analyze the engineering specification.
2. Break the work down into individual tickets following these rules:
   - **Size**: Small enough to implement in one session.
   - **Testability**: Each ticket must be independently testable (unit/integration).
   - **Ordering**: Tickets must be ordered logically by dependency.

3. **Ticket Creation**:
   - Check if the `gh` (GitHub) CLI is available.
   - If available, create the tickets as GitHub Issues directly.
   - If NOT available, save the tickets as markdown files in `.scratch/tickets/` (e.g., `.scratch/tickets/01-setup-models.md`, `.scratch/tickets/02-api-endpoints.md`).

4. Each ticket should contain:
   - Title
   - Description and Context
   - Acceptance Criteria (including specific test requirements)
   - Technical Implementation Notes

5. Summarize the created tickets for the user.

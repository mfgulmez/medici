---
name: implement
description: >-
  End-to-end implementation workflow. Use when the user says "implement this",
  provides a spec or tickets, or wants to build a feature from start to finish.
---

# Implement Workflow

This workflow ensures a complete, end-to-end implementation for the Medici project.

## Implementation Steps

1. **Read and Understand**: Read the spec/issue completely first.
2. **Domain Vocabulary**: Review `CONTEXT.md` to ensure your naming aligns with the project's domain language.
3. **Plan**: Identify which files to change and define the test seams.
4. **Confirm**: Confirm the implementation plan and test seams with the user before writing any code.
5. **Implement in Slices**: Implement the feature in vertical slices using the `tdd` skill (red-green-refactor).
6. **Lint and Type Check**: After each slice, run:
   - `uv run ruff check .`
   - `uv run mypy src`
7. **Test Coverage**: After all slices are implemented, verify tests pass and coverage threshold (68%) is met:
   - `uv run pytest --cov=src --cov-fail-under=68`
8. **Frontend Build**: If there are changes to the frontend (`src/dashboard-client/`), verify that it builds successfully.
9. **Knowledge Graph**: Update the knowledge graph:
   - `graphify update .`
10. **Summarize**: Provide a summary of the changes made and any next steps to the user.

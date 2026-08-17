---
name: code-review
description: "Review code against standards, spec, and identify smells."
---

# Code Review

Perform a two-axis review: **Standards** and **Spec**.

## Review Process
1. **Pin the Fixed Point**: Review the specific `git diff` or provided code changes.
2. **Identify Spec**: Compare the changes against the original spec, issue, or ticket.
3. **Identify Standards**: Ensure the code adheres to Medici's strict standards.

## Medici Standards to Enforce
- **Linter**: Must pass `ruff` rules (specifically E, F, I, UP). Run `uv run ruff check .`.
- **Typing**: Must pass `mypy` strict mode. Run `uv run mypy src`.
- **Coverage**: The test coverage must maintain or exceed the 68% threshold.
- **Security**:
  - Secure handling of financial data.
  - Proper API key management (no hardcoded secrets).
  - SQL injection prevention (use parameterized queries or ORM).

## Code Smells (Baseline)
Check both Python and React code for common smells:
- **God Functions**: Functions that do too much. Break them down.
- **Missing Type Hints**: All Python functions should have complete signature types.
- **Bare `except`**: Avoid `except:`. Always specify the exception type (e.g., `except Exception as e:`).
- **Mutable Default Arguments**: E.g., `def foo(items=[]):` -> use `None` instead.

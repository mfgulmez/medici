---
name: tdd
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
---

# Test-Driven Development (TDD)

TDD is the red → green → refactor loop. This skill defines the Medici-specific workflow for creating tests worth keeping.

When exploring the codebase, read `CONTEXT.md` (if it exists) so test names and interface vocabulary match the project's domain language.

## Seams — where tests go
A seam is the public boundary you test at. Test only at pre-agreed seams. Before writing any test, write down the seams under test and confirm them with the user.

## The Medici Red-Green-Refactor Loop
Follow this sequence strictly:

1. **RED**: Write a failing test first.
   - Run the test and ensure it fails: `uv run pytest tests/unit/test_<module>.py -x -v`
2. **GREEN**: Implement the minimal code necessary to pass the test.
   - Re-run the same test to verify it passes.
3. **REFACTOR**: Clean up the implementation without breaking tests.
   - Run linter: `uv run ruff check .`
   - Run type checker: `uv run mypy src`
   - Re-run the test to ensure it still passes.

## Test Organization & Naming
- **Naming Convention**: `test_<behavior>_<scenario>` (e.g., `test_signal_generation_with_insufficient_data_raises_error`)
- **Unit Tests**: Place in `tests/unit/` and mark with `@pytest.mark.unit`
- **Integration Tests**: Place in `tests/integration/` and mark with `@pytest.mark.integration`

## Mocking Rules
- **Boundary Mocking ONLY**: Mock at system boundaries (e.g., external APIs like TEFAS, Yahoo Finance, KAP; Redis; system time).
- **Internal Modules**: Do not mock internal modules. Let the real code run if it's within the application boundary.
- **Tools**: Use `pytest-mock` (via the `mocker` fixture) for mocking.
- **Async Testing**: Use `pytest-asyncio` for all asynchronous tests.

Refer to `references/testing-patterns.md` for specific Python/pytest examples.

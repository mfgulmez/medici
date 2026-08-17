---
name: diagnose
description: >-
  Diagnosis loop for hard bugs and performance regressions. Use when the user says
  "diagnose", "debug this", or reports something broken, throwing, failing, or slow.
---

# Diagnosing Bugs

A discipline for hard bugs. Skip phases only when explicitly justified.

When exploring the codebase, read `CONTEXT.md` (if it exists) to get a clear mental model of the relevant modules.

## Redact

**Redact every secret before showing output** — write `<REDACTED>` in its place. This includes API keys, tokens, financial data, and auth headers.

## Phase 1 — Build a Feedback Loop

**This is THE skill.** Everything else is mechanical. If you have a **tight** pass/fail signal for the bug, you will find the cause. If you don't, no amount of staring at code will save you.

Spend disproportionate effort here.

### Initial Checks
- Read `backend_logs.txt` and `errors.txt` if they exist
- Check recent git changes: `git log --oneline -10`

### Ways to construct a loop — try in this order

1. **Failing test** — `uv run pytest tests/unit/test_<module>.py -x -v` at whatever seam reaches the bug
2. **FastAPI test client** — use `httpx.AsyncClient` with the ASGI app for endpoint issues
3. **CLI invocation** — run a script with fixture input, diff stdout against known-good
4. **Playwright script** — for dashboard/frontend bugs (already a dependency)
5. **Replay a trace** — save a real request/payload and replay through the code path in isolation
6. **Throwaway harness** — minimal subset of the system that exercises the bug path
7. **Property/fuzz loop** — for "sometimes wrong output", run random inputs and look for the failure mode
8. **Bisection** — if bug appeared between two known states: `git bisect run <test-command>`
9. **Differential loop** — run same input through old vs new version, diff outputs

### Tighten the loop

Treat the loop as a product. Once you have _a_ loop, **tighten** it:
- Can I make it faster? (Skip unrelated init, narrow test scope)
- Can I make the signal sharper? (Assert on the specific symptom, not "didn't crash")
- Can I make it more deterministic? (Pin time, seed RNG, isolate filesystem)

### When you genuinely cannot build a loop

Stop and say so explicitly. List what you tried. Ask the user for access to the environment, a log dump, or permission to add temporary instrumentation. Do **not** proceed to hypothesize without a loop.

### Completion criterion — a tight loop that goes red

Phase 1 is done when you can name **one command** that you have **already run** and seen fail on _this_ bug.

## Phase 2 — Hypothesize and Test

1. List 3-5 hypotheses ranked by likelihood
2. For each, describe the evidence that would confirm or refute it
3. Test one at a time using the feedback loop from Phase 1

### Medici-specific failure domains

| Domain | What to check |
|:-------|:-------------|
| Market data | pytefas, yfinance, isyatirimhisse connections and response format |
| Database | `medici.db` (SQLite) — schema, data integrity, locked DB |
| Async/worker | ARQ worker status, Redis connection, job queue state |
| Signals | Signal engine pipeline — indicator calculation, threshold logic |
| Dashboard API | FastAPI route handlers, request validation, response serialization |
| Frontend | React component state, API call responses, build errors |

## Phase 3 — Fix

1. Write a test that specifically fails due to this bug (if not already done in Phase 1)
2. Implement the minimal fix
3. Verify the fix: `uv run pytest -x -v`, `uv run ruff check .`, `uv run mypy src`
4. Run the full test suite: `uv run pytest`

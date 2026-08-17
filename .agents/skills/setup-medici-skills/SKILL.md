---
name: setup-medici-skills
description: >-
  Run-once setup skill that configures the Medici project's AI agent skills.
  Use when skills have just been installed or when the project configuration needs refreshing.
---

# Setup Medici Skills

One-time configuration for the Medici project's AI agent skill suite.

## When to Run

Run this once after initial skill installation, or when:
- New team members join and need to understand the skill setup
- The project structure has significantly changed
- CONTEXT.md needs regeneration

## Steps

### 1. Verify Skill Discovery

Check that all skills are properly structured:

```
List all SKILL.md files under .agents/skills/ and verify each has valid YAML frontmatter with `name` and `description` fields.
```

### 2. Validate CONTEXT.md

Read `CONTEXT.md` at the project root. If it doesn't exist or is stale:

1. Scan `src/` subpackages to identify all modules
2. Read `README.md` for project overview
3. Generate a fresh `CONTEXT.md` using the template in the domain-language rule
4. Confirm the glossary with the user

### 3. Configure Issue Tracker

Verify GitHub Issues is accessible:
```bash
gh issue list --limit 1
```

If `gh` CLI is not available, note this for the user. The `to-tickets` skill will fall back to creating local markdown files in `.scratch/tickets/`.

### 4. Validate ADR Directory

Ensure `docs/adr/README.md` exists. If not, create it with the standard ADR template.

### 5. Verify Tool Chain

Run the following checks and report results:
```bash
uv run ruff check . --statistics
uv run mypy src --no-error-summary
uv run pytest --co -q | tail -5
```

### 6. Report

Print a summary:
- Number of skills discovered
- Number of rules active
- CONTEXT.md status (exists / missing / stale)
- ADR directory status
- Tool chain status (ruff, mypy, pytest)
- Issue tracker status (gh CLI available / not)
- Knowledge graph status (graphify-out/ exists / not)

---
trigger: always_on
description: Safety guardrails preventing destructive git operations. Protects uncommitted work and shared branches.
---

## Git Guardrails

These rules prevent accidental data loss through destructive git operations.

### Never Do Without Explicit User Confirmation
- `git push --force` or `git push --force-with-lease` on shared branches (`main`, `master`, `develop`)
- `git reset --hard` when there are uncommitted changes
- `git clean -fd` on tracked directories
- `git checkout -- .` when there are uncommitted changes
- Deleting branches that have unmerged commits

### Always Do
- Commit or stash before switching branches
- Use `git status` before any destructive operation to check for uncommitted work
- Prefer `git stash` over discarding changes
- Use descriptive commit messages following the pattern: `<type>(<scope>): <description>`
  - Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`
  - Scope: the Medici module affected (e.g., `signals`, `portfolio`, `dashboard`)
  - Example: `feat(signals): add RSI divergence detection`
- Link related issues in commit message: use `Closes #<issue-id>` or `Fixes #<issue-id>` for resolved work, and `Refs #<issue-id>` for partial or ongoing changes
- Respect `.gitignore` — never force-add ignored files

### Branch Naming
- Feature branches: `feat/<short-description>`
- Bug fixes: `fix/<short-description>`
- Refactors: `refactor/<short-description>`

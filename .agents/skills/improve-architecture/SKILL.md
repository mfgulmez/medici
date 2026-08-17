---
name: improve-architecture
description: "Analyze code structure for architectural improvements and adherence to clean architecture."
---

# Improve Architecture

Analyze the codebase structure to identify areas for architectural refactoring.

## Areas to Check
1. **Module Boundary Clarity**: Are the subpackages within `src/` (e.g., backtest, core, dashboard, services, signals) cohesive?
2. **Dependency Direction**: Enforce clean architecture principles. Dependencies should point inward: `core` ← `services` ← `dashboard`.
3. **Testability Seams**: Are modules decoupled enough to easily substitute external dependencies for testing?
4. **Duplication**: Identify duplication across modules that could be abstracted.

## Tools
- **Graphify**: Use the knowledge graph to analyze architectural dependencies. Run:
  `graphify query "architecture dependencies between modules"`
- Review `docs/adr/` (Architecture Decision Records) to understand the context behind current design choices.

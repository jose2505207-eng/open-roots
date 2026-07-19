# ADR-0002: Monorepo tooling — venv + pip, npm workspaces, Make

Status: accepted · Date: 2026-07-19

## Context
The repo mixes Python (API, worker, modules) and TypeScript (web shell, UI packages).
Forcing both into one monorepo framework (Nx, Bazel, Pants) adds complexity a small
team does not need. The development machines and CI already have Python 3.12, Node 24,
npm 11, Docker, and GNU Make; `uv` and `pnpm` are not universally present.

## Decision
- Python: stdlib `venv` + pip **editable installs** of each package
  (`pip install -e apps/api[dev] -e packages/module-sdk …`). Shared tool config
  (ruff, mypy, pytest) lives in the root `pyproject.toml`.
- TypeScript: npm workspaces (`apps/web`, later `packages/shared-types`, `packages/ui`).
- Task running: a single root `Makefile` (`make setup|dev|test|lint|typecheck|…`).
- `uv` may be adopted later as a drop-in accelerator; nothing depends on it.

## Consequences
Boring, dependable, zero new global tooling. Cross-package Python dependency graphs
stay explicit in each `pyproject.toml`. If the package count grows past ~15, revisit
(uv workspaces are the likely upgrade).

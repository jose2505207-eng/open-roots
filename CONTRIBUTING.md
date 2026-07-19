# Contributing to Open Roots

Thank you for considering a contribution. Note: until the [LICENSE](LICENSE)
decision is finalized, external contributions cannot be merged.

## Development setup

See the Quickstart in [README.md](README.md). All work must keep
`make test lint typecheck` green and the platform runnable with `make dev`.

## How to contribute

- **Bugs / features**: open an issue using the templates in `.github/`.
- **Modules**: the intended extension point. Read `docs/modules/` — modules build
  against `packages/module-sdk` and public core APIs only, never platform internals.
- **Core changes**: propose significant design changes as an ADR in `docs/adr/`
  (copy an existing ADR as the template) before implementing.

## Pull requests

- Small, coherent commits; imperative subject lines (`feat: …`, `fix: …`, `docs: …`).
- Include tests for behavior changes; never weaken or delete tests to get a pass.
- No new dependencies without a sentence in the PR (and ADR if architectural)
  explaining why.
- Respect module boundaries: no cross-module imports, no reaching into another
  owner's database schema, versioned events only.
- Security-sensitive changes (auth, tenancy, uploads, permissions) require tests
  proving isolation.

## Code style

Enforced by tooling, not opinion: `ruff` (lint + format) and `mypy` for Python,
`eslint`/`tsc` for TypeScript. Run `make lint typecheck` before pushing.

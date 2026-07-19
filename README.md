# Open Roots

An open-source, extensible platform for regenerative agriculture, land restoration,
and rural operations. Open Roots provides the shared foundation — identity, tenancy,
spatial workspace, datasets, jobs, events, and a first-class module system — while
independent modules own their domain logic:

- **Keyline Studio** — terrain & watershed analysis, drone imagery/DTM processing,
  keyline design, GIS layers (integration adapter).
- **AgaveField** — farm & field operations: work orders, observations, tasks,
  crews, offline-friendly data collection.
- **Future modules** — soil health, water management, grazing, reforestation,
  carbon reporting, equipment, training, open datasets, AI assistants, and
  community-built modules.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full design and
[docs/architecture/implementation-checklist.md](docs/architecture/implementation-checklist.md)
for delivery status. **Status: Phase 1 (foundation) — pre-alpha.**

## Quickstart

Prerequisites: Python 3.12+, Node 20+, Docker with Compose v2+, GNU Make.

```bash
cp .env.example .env          # local defaults work out of the box
make setup                    # venv + editable installs + npm install
make dev                      # start postgres/postgis, redis, minio, api, worker
make dev-web                  # start the Vite dev server (separate terminal)
```

- API: http://localhost:8100 — health at `/health`, readiness at `/ready`,
  OpenAPI docs at `/docs`
- Web shell: http://localhost:5273
- MinIO console: http://localhost:9101

Host ports intentionally avoid the standalone Keyline Studio dev stack
(8000/5173/9000/9001) so both run side by side during migration; override the
`*_PORT` variables in `.env` to change bindings.

## Common commands

```bash
make setup       # install backend + frontend dependencies
make dev         # docker compose up (infra + api + worker)
make dev-web     # frontend dev server on the host
make test        # backend test suite
make lint        # ruff lint + format check
make typecheck   # mypy
make migrate     # alembic upgrade head        (Phase 2)
make seed        # development seed data       (Phase 2)
make module-check# module boundary guardrails  (Phase 3)
```

## Repository layout

```
apps/        api (FastAPI) · worker · web (React/Vite)
packages/    module-sdk · core-domain · event-contracts · geospatial · shared-types · ui
modules/     keyline-studio · agave-field (+ community modules)
infrastructure/  docker · migrations · observability
docs/        architecture · adr · module developer guide
tests/       integration · contract · security · e2e
```

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md),
and the module developer guide in [docs/modules/](docs/modules/). Security reports:
see [SECURITY.md](SECURITY.md).

## License

License is **not yet finalized** — see [LICENSE](LICENSE). The project owner must
make the final licensing decision before public release.

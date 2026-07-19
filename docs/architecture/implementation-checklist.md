# Implementation checklist

Working checklist for the Open Roots backbone. Each phase must leave the platform
runnable (`make dev`) and green (`make test lint typecheck`).

## Phase 1 — Foundation (this phase)
- [x] Inspect repository; record current state (`current-state.md`)
- [x] git repository, `.gitignore`, small coherent commits
- [x] ADRs 0001–0008
- [x] Monorepo layout (`apps/`, `packages/`, `modules/`, `infrastructure/`, `docs/`, `tests/`)
- [x] Python tooling: venv + editable installs, ruff, mypy, pytest (root config)
- [x] Typed settings with startup validation + clear errors (`openroots_api.config`)
- [x] Structured JSON logging with request IDs
- [x] FastAPI app factory, `/health`, `/ready`, structured error responses
- [x] Worker scaffold with heartbeat logging
- [x] `ModuleManifest` typed contract in `packages/module-sdk` + tests
- [x] Web shell scaffold (Vite + React + TS)
- [x] docker-compose: postgres+postgis, redis, minio (+bucket init), api, worker
- [x] `.env.example`, Makefile targets (`setup dev test lint typecheck …`)
- [x] GitHub Actions CI (backend, frontend, compose validation)
- [x] OSS docs (README, CONTRIBUTING, SECURITY, GOVERNANCE, ROADMAP, …)

## Phase 2 — Core domain
- [ ] SQLAlchemy 2 models in `core` schema: users, orgs, memberships, roles,
      farms, projects, project memberships, fields, boundaries (PostGIS), assets,
      datasets (+lineage), file objects, jobs, api keys, audit records
- [ ] Alembic environment in `infrastructure/migrations` (core branch)
- [ ] Auth: Argon2 passwords, JWT access + rotating refresh tokens
- [ ] Policy engine (actor, action, resource) — single enforcement point
- [ ] Tenant-scoped repository pattern; org context required on every query
- [ ] `/api/v1/{auth,organizations,projects,farms,fields,datasets,files,jobs,audit}`
- [ ] `/ready` gains real DB/Redis/MinIO checks (deferred from Phase 1 — no clients existed)
- [ ] Signed-URL file upload/download; checksum + MIME verification; size limits
- [ ] Tenant-isolation test suite (`tests/security/`) — org A cannot read org B
- [ ] Permission tests; audit-record tests; seed data (`make seed`)

## Phase 3 — Module system
- [ ] Registry: discovery from config, manifest validation, compatibility checks
- [ ] Lifecycle hooks: register/install/migrate/enable/disable/health_check/uninstall
- [ ] Org-level (and project-level) activation APIs: `/api/v1/modules`
- [ ] Module config validation against manifest `config_schema`
- [ ] Module health aggregation endpoint; navigation contributions API
- [ ] Module route mounting under `/api/v1/modules/{module_id}/` + OpenAPI grouping
- [ ] `make module-check` guardrail (imports + schema access lint)
- [ ] `openroots module create <id>` generator (manifest, backend pkg, frontend
      entry, permissions, events, migrations, tests, docs)
- [ ] Module contract tests (`tests/contract/`)

## Phase 4 — Events & jobs
- [ ] `packages/event-contracts`: envelope + versioned payloads for the core event set
- [ ] `core.event_outbox` + transactional write helper
- [ ] Outbox dispatcher in worker; Redis Streams `EventTransport`
- [ ] Consumer inbox tables + idempotency helpers; outbox/idempotency tests
- [ ] `JobBackend` (Dramatiq) + `core.jobs` state machine
      (queued/running/waiting/succeeded/failed/cancelled)
- [ ] Stages, progress %, messages, retries, cancellation, parent/child pipelines
- [ ] `/api/v1/jobs` + job lifecycle tests; `/api/v1/events` (audit/read API)

## Phase 5 — Frontend shell
- [ ] Auth flow, org/farm/project selectors, module navigation from manifests
- [ ] Dashboard, dataset library, jobs monitor (stage, %, elapsed, logs, retry)
- [ ] Map workspace (MapLibre): base maps, boundary layers, GeoJSON/raster layers,
      visibility/order/opacity, legends, inspection, module layer registration
- [ ] Module management UI; notifications; settings; error boundaries;
      loading/empty states; connectivity indicator
- [ ] `packages/shared-types` generated from OpenAPI; `packages/ui` components

## Phase 6 — Reference modules
- [ ] AgaveField skeleton: work orders, tasks, observations, photos, statuses,
      assignees, own schema, map layers, events
- [ ] Keyline Studio adapter: manifest, concept mapping, job submission wrapper,
      artifact registration, event publishing, frontend routes/layers
- [ ] Workflow layer + reference workflow: analysis → proposal → human approval →
      work order → linked observation (full lineage)
- [ ] End-to-end test of the 12-step critical flow (fake Keyline processor allowed
      in tests only; production paths never return fake geospatial results)

## Phase 7 — Offline & hardening
- [ ] IndexedDB offline queue; reference flow: observation captured offline → synced
- [ ] Client UUIDs, idempotency keys, retry queue, attachment upload recovery
- [ ] Conflict strategy: last-write-wins + conflict flag + human resolution UI (documented)
- [ ] Rate limiting, security headers, CSRF, malware-scan adapter, dependency scanning
- [ ] OpenTelemetry tracing; metrics; error-tracking adapter; worker health
- [ ] Deployment validation (cloud + low-connectivity profile); docs pass

## Security risk register (tracked from Phase 1)
| Risk | Severity | Mitigation phase |
|---|---|---|
| Cross-tenant data leakage | critical | 2 (repos + tests) |
| IDOR on datasets/files/jobs | high | 2 (object-level authz) |
| Unsigned/unvalidated uploads | high | 2 (MIME, size, checksum, scan adapter) |
| Module permission escalation | high | 3 (namespaced perms, policy engine) |
| Event/job payload injection | medium | 4 (schema-validated payloads) |
| Offline sync replay/conflicts | medium | 7 (idempotency keys, conflict flags) |
| Secrets in logs/responses | medium | 1+ (structlog processors, settings redaction) |

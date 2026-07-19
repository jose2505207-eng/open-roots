# Open Roots — Architecture

Open Roots is a modular platform for regenerative agriculture, land restoration, and
rural operations. The core is a neutral orchestrator: identity, tenancy, spatial
workspace, datasets, jobs, events, and a first-class module system. Domain logic lives
in modules (Keyline Studio, AgaveField, and future community modules).

## 1. Architectural style

**Modular monolith** (ADR-0001). One deployable API service, one worker service, one
frontend shell — with hard internal boundaries:

- Modules live in `modules/*` and depend only on `packages/module-sdk`,
  `packages/event-contracts`, and public core service interfaces.
- The core never imports from `modules/*` except through the module registry.
- Each module owns a private PostgreSQL schema (ADR-0007); cross-module access happens
  through versioned events and public service contracts — never table reads.
- The event transport and job backend hide behind interfaces so a module can be
  extracted into a separate service later without rewriting either side.

```mermaid
flowchart TB
    subgraph Client
        WEB["React shell (Vite SPA / PWA)"]
    end

    subgraph Core["Open Roots core (FastAPI, apps/api)"]
        AUTH["Identity & tenancy\nusers · orgs · projects · roles"]
        WORKSPACE["Workspace\nfarms · fields · boundaries · assets"]
        CATALOG["Dataset & file catalog\nlineage · checksums · S3 refs"]
        JOBS["Job orchestration\nstates · stages · progress"]
        EVENTS["Event system\noutbox → dispatcher → consumers"]
        MODREG["Module registry\nmanifests · lifecycle · activation"]
        POLICY["Policy engine\npermission checks"]
        AUDIT["Audit log"]
    end

    subgraph Modules["Modules (modules/*)"]
        KLS["Keyline Studio adapter\n(anti-corruption layer)"]
        AGF["AgaveField\nwork orders · observations · offline sync"]
        FUT["Future modules\nsoil · water · grazing · carbon ..."]
    end

    subgraph Infra[Infrastructure]
        PG[("PostgreSQL + PostGIS\ncore schema + one schema per module")]
        REDIS[("Redis\nqueues · event transport")]
        S3[("S3 / MinIO\nimagery · DTMs · artifacts")]
        WORKER["Worker (apps/worker)\nbackground jobs · outbox dispatch"]
    end

    WEB -->|"/api/v1"| Core
    Modules -->|"module SDK: routes, permissions,\nevents, jobs, health"| MODREG
    Modules --> EVENTS
    Modules --> JOBS
    Core --> PG
    Core --> REDIS
    Core --> S3
    WORKER --> REDIS
    WORKER --> PG
    WORKER --> S3
    EVENTS -. "versioned events" .- Modules
```

## 2. Repository structure

```text
open-roots/
├── apps/
│   ├── api/                 # FastAPI core service (openroots_api)
│   ├── worker/              # Background worker (openroots_worker)
│   └── web/                 # React + Vite application shell
├── packages/
│   ├── core-domain/         # Core entities & services (Phase 2)
│   ├── module-sdk/          # ModuleManifest + OpenRootsModule contracts
│   ├── event-contracts/     # Versioned event envelope & payload schemas (Phase 4)
│   ├── geospatial/          # Shared geometry/CRS helpers (Phase 2)
│   ├── shared-types/        # TS types generated from OpenAPI (Phase 5)
│   └── ui/                  # Shared accessible React components (Phase 5)
├── modules/
│   ├── keyline-studio/      # Integration adapter (Phase 6)
│   └── agave-field/         # Reference module (Phase 6)
├── infrastructure/
│   ├── docker/              # Dockerfiles
│   ├── migrations/          # Alembic environment (core + per-module ordering)
│   └── observability/       # Logging/tracing/metrics config
├── docs/
│   ├── architecture/        # Current state, checklist, deep dives
│   ├── modules/             # Module developer guide
│   └── adr/                 # Architecture decision records
├── tests/                   # integration / contract / security / e2e
├── docker-compose.yml
├── Makefile
└── .env.example
```

Tooling (ADR-0002): stdlib `venv` + pip editable installs for Python, npm workspaces
for TypeScript, `make` as the cross-language task runner. No monorepo framework.

## 3. Core entity model

```mermaid
erDiagram
    ORGANIZATION ||--o{ MEMBERSHIP : has
    USER ||--o{ MEMBERSHIP : has
    ORGANIZATION ||--o{ FARM : owns
    ORGANIZATION ||--o{ PROJECT : owns
    PROJECT ||--o{ PROJECT_MEMBERSHIP : has
    FARM ||--o{ FIELD : contains
    PROJECT }o--o{ FIELD : scopes
    FIELD ||--o| BOUNDARY : "spatial boundary"
    FARM ||--o| BOUNDARY : "spatial boundary"
    ORGANIZATION ||--o{ ASSET : owns
    ORGANIZATION ||--o{ DATASET : owns
    DATASET ||--o{ DATASET : "lineage (parents)"
    DATASET ||--o{ FILE_OBJECT : contains
    ORGANIZATION ||--o{ JOB : scopes
    JOB ||--o{ JOB : "parent/child"
    JOB }o--|| MODULE : "source module"
    ORGANIZATION ||--o{ MODULE_ACTIVATION : enables
    MODULE ||--o{ MODULE_ACTIVATION : "activated as"
    ORGANIZATION ||--o{ AUDIT_RECORD : records
    ORGANIZATION ||--o{ EVENT_OUTBOX : emits
    PROJECT ||--o{ WORKFLOW : runs
    ORGANIZATION ||--o{ OBSERVATION : records
    ORGANIZATION ||--o{ WORK_ORDER : records
```

Conventions for every core table: UUID primary keys (client-generatable for offline
safety), `organization_id` on all tenant-scoped rows (indexed), `created_at` /
`updated_at`, soft provenance (`created_by`, `source_module`). Spatial entities store
PostGIS `geometry(..., 4326)` plus `bbox`, computed `area_m2`, `crs` metadata, and
version timestamps. `OBSERVATION` and `WORK_ORDER` exist in core as *shared
identifiers and minimal common fields*; AgaveField owns their operational detail in
its own schema, keyed by the shared ID.

## 4. Module system

### 4.1 Manifest (typed contract — implemented in `packages/module-sdk`)

```python
class ModuleManifest(BaseModel):
    module_id: ModuleId            # ^[a-z][a-z0-9-]{2,63}$, e.g. "keyline-studio"
    name: str
    version: SemVer                # module's own version
    description: str
    maintainer: str
    license: str
    core_api_version: str          # required core API version range, e.g. ">=1,<2"
    dependencies: list[ModuleDependency]          # other modules, with version ranges
    optional_dependencies: list[ModuleDependency]
    backend_capabilities: list[str]               # e.g. "jobs", "events", "routes"
    frontend_entry: str | None                    # shell registration entry point
    navigation: list[NavigationContribution]
    permissions: list[PermissionDefinition]       # namespaced "module_id:action"
    config_schema: dict | None                    # JSON Schema for module config
    events_published: list[EventBinding]          # (event_type, schema_version)
    events_subscribed: list[EventBinding]
    job_types: list[JobTypeDefinition]
    migrations_path: str | None                   # module-owned Alembic scripts
    health_check: HealthCheckInfo | None
    api_prefix: str | None                        # mounted at /api/v1/modules/{id}/
    status: ModuleStatus                          # experimental | beta | stable | deprecated
```

### 4.2 Lifecycle

`register → install → migrate → enable → (health_check)* → disable → uninstall`

- Registration is **compile-time trusted** (ADR-0008): modules are Python packages
  listed in configuration; no dynamic execution of uploaded code. A future path for
  signed external packages is documented in `docs/modules/`.
- Activation is per-organization (and per-project where the module declares it).
- `disable` never deletes data. `uninstall` requires an explicit
  `destroy_data=true` confirmation and is audited.
- Compatibility (core API range), dependency, and configuration validation run at
  registration and enablement; failures degrade gracefully — a broken optional
  module is reported unhealthy, not fatal to the platform.

### 4.3 Module boundaries (enforced)

A module must not: query another module's schema, import another module's internals,
write core tables outside core services, assume optional modules exist, or publish
unversioned events. `make module-check` (Phase 3) lints imports and schema access;
CI runs contract tests against each manifest.

## 5. Event system

Versioned envelope (implemented in `packages/event-contracts`, Phase 4):

```json
{
  "event_id": "uuid",
  "event_type": "dataset.processing_completed",
  "schema_version": 1,
  "occurred_at": "2026-07-19T18:00:00Z",
  "actor": {"type": "user|service|system", "id": "uuid"},
  "organization_id": "uuid",
  "project_id": "uuid | null",
  "correlation_id": "uuid",
  "causation_id": "uuid | null",
  "source_module": "keyline-studio",
  "trace": {"traceparent": "..."},
  "payload": { "…versioned, schema-validated…" }
}
```

Flow: domain change + event row are written in **one transaction** to
`core.event_outbox` → the outbox dispatcher (worker) publishes to the transport
(Redis Streams initially, behind an `EventTransport` interface — ADR-0006) → consumers
record processed `event_id`s in a per-consumer inbox table, making them idempotent.

## 6. Jobs and pipelines

```json
{
  "id": "uuid", "organization_id": "uuid", "project_id": "uuid | null",
  "source_module": "keyline-studio", "job_type": "terrain_analysis",
  "status": "queued|running|waiting|succeeded|failed|cancelled",
  "stage": "generate_contours", "progress_pct": 62,
  "progress_message": "Generating 1 m contours",
  "input_refs": ["dataset:…"], "output_refs": ["dataset:…"],
  "error": {"code": "…", "message": "…"} ,
  "retry_count": 1, "parent_job_id": "uuid | null",
  "correlation_id": "uuid", "trace_id": "…",
  "created_at": "…", "started_at": "…", "finished_at": "…"
}
```

Pipelines are parent jobs with ordered/dependent child stages. Execution uses
Dramatiq on Redis (ADR-0005) behind a `JobBackend` interface; job state lives in
PostgreSQL (the queue is delivery, not the source of truth). Large artifacts go to
S3/MinIO; the database stores metadata, checksums, ownership, and object URIs only.

## 7. Dataset catalog and lineage

Datasets (drone imagery, orthomosaics, DTM/DSM, GeoTIFF, GeoJSON, KML,
shapefile/geopackage, CSV, soil tests, photos, reports, recommendations) carry:
ownership (org/project/module), type + MIME + size + checksum, storage URI, spatial
extent + CRS + resolution, source, processing lineage (`parent_dataset_ids` +
producing `job_id`), visibility, license, and version. Lineage makes a keyline plan
traceable back through DTM → orthomosaic → drone capture → project.

## 8. Frontend shell

Vite + React SPA (ADR-0004) with react-router, TanStack Query, MapLibre GL, PWA
foundations, IndexedDB offline queue (Phase 7). The shell provides auth, org/farm/
project context, module navigation *generated from enabled manifests*, dashboard, map
workspace, jobs monitor, dataset library, notifications, and settings. Modules
contribute routes, nav entries, dashboard cards, map layers/tools, detail panels, and
settings sections through a compile-time `ModuleFrontend` registration interface
(shaped to allow module federation later without committing to it now).

## 9. Keyline Studio migration strategy

Keyline Studio keeps running independently. The `modules/keyline-studio` adapter is
an **anti-corruption layer**: it registers the manifest; maps Open Roots orgs/farms/
projects/fields/datasets to Keyline concepts; wraps existing analysis APIs; submits
terrain jobs through the shared job interface with stage/progress reporting;
publishes `keyline.*` and `dataset.*` events; and registers produced DTM/orthophoto/
keyline artifacts in the shared catalog **by reference** (no duplication of large
geospatial files). Legacy models never leak into core types. Migration is
strangler-style: adapter first, then incremental movement of flows behind the
adapter, with the standalone app preserved throughout.

## 10. AgaveField strategy

`modules/agave-field` is the reference module proving the contract: work orders,
tasks, observations, photos, statuses, assignees in its own schema; map layer
registration; event publish/consume; and the offline observation reference flow
(client UUIDs, idempotency keys, pending-change queue, sync status, last-write-wins
with conflict flagging — documented in `docs/architecture/`). The cross-module
workflow (keyline analysis → human-approved proposal → work order → linked
observation) runs through the workflow layer and events only.

## 11. Security model

- Sessions: JWT access + rotating refresh tokens; Argon2 password hashing; interface
  for an external IdP adapter later.
- Tenancy: every org-scoped query goes through repositories that require an
  organization context; tenant-isolation tests are mandatory (Phase 2 onward).
- Policy-based authorization: central policy engine evaluating (actor, action,
  resource) with module-registered permissions; no scattered role checks.
- Object storage: signed URLs only; MIME sniffing + size limits + malware-scan
  adapter interface on upload; path-traversal-safe key generation.
- Rate limiting, security headers, strict CORS, CSRF where cookies are used,
  structured non-leaky errors, audit trail for sensitive actions, no secrets in
  logs or API responses.

Top risks tracked in `docs/architecture/implementation-checklist.md`: cross-tenant
leakage (highest), insecure direct object references on datasets/files, job/event
payload injection, oversized uploads, module permission escalation, offline-sync
replay conflicts.

## 12. Delivery phases

1. **Foundation** — repo, tooling, compose infra, config, CI (this phase).
2. **Core domain** — identity, tenancy, workspace, datasets, jobs, audit.
3. **Module system** — manifest registry, lifecycle, activation, contract tests.
4. **Events & jobs** — outbox, dispatcher, idempotent consumers, progress, job UI.
5. **Frontend shell** — auth, context, navigation, map, catalog, jobs monitor.
6. **Reference modules** — AgaveField, Keyline adapter, cross-module workflow.
7. **Offline & hardening** — sync flow, security tests, observability, deploy docs.

Each phase leaves the platform runnable; details and acceptance criteria live in
`docs/architecture/implementation-checklist.md`.

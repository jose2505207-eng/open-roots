# Module developer guide

> Phase 1 skeleton — expanded in Phase 3 when the registry and generator land.

Modules are how Open Roots grows. A module is a package that declares a
`ModuleManifest` (see `packages/module-sdk`) and implements the `OpenRootsModule`
protocol. Modules build against **public contracts only**:

- `packages/module-sdk` — manifest, lifecycle hooks, registries
- `packages/event-contracts` — versioned event envelopes and payloads
- Core service interfaces and versioned APIs (`/api/v1/…`)
- Shared identifiers (organization, project, field, dataset, job UUIDs)

## Rules

A module must NOT:
- query another module's database schema (each module owns exactly one schema);
- import another module's internal code;
- modify core tables outside approved services or migration hooks;
- assume an optional module is installed (declare dependencies in the manifest);
- publish events without a `schema_version`.

## Lifecycle

`register → install → migrate → enable → health_check* → disable → uninstall`

Disabling never deletes data. Uninstall requires explicit `destroy_data=true` and is
audited.

## Distribution

Modules are compile-time trusted packages in `modules/` (ADR-0008). The future path
for community distribution is signed packages with an admin-reviewed install flow —
uploaded code is never executed dynamically.

## Getting started (Phase 3+)

```bash
openroots module create soil-health
```

generates: manifest, backend package (own schema + migrations), frontend entry,
permission definitions, event contracts, tests, and docs.

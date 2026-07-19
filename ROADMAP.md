# Roadmap

Authoritative task-level detail lives in
[docs/architecture/implementation-checklist.md](docs/architecture/implementation-checklist.md).

## Backbone (current)

| Phase | Scope | Status |
|---|---|---|
| 1 | Foundation: repo, tooling, compose infra, config, CI, docs | ✅ in progress |
| 2 | Core domain: identity, tenancy, workspace, datasets, jobs, audit | ⬜ |
| 3 | Module system: manifest, registry, lifecycle, activation, guardrails | ⬜ |
| 4 | Events & jobs: outbox, dispatcher, idempotent consumers, progress | ⬜ |
| 5 | Frontend shell: auth, context, navigation, map, catalog, jobs UI | ⬜ |
| 6 | Reference modules: AgaveField, Keyline adapter, cross-module workflow | ⬜ |
| 7 | Offline foundation & hardening: sync, security tests, observability | ⬜ |

## After the backbone

- Soil-health monitoring module
- Water-management planning module
- Grazing management module
- Reforestation & habitat restoration module
- Carbon & impact reporting module
- Equipment management module
- Farmer training module
- Open datasets & data commons
- AI assistants and decision-support tools
- Signed third-party module distribution (see ADR-0008)

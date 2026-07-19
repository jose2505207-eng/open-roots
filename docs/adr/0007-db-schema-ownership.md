# ADR-0007: Database ownership — core schema + one PostgreSQL schema per module

Status: accepted · Date: 2026-07-19

## Context
One PostgreSQL instance keeps operations simple, but modules must not couple through
tables, or extraction later becomes a rewrite.

## Decision
- Core tables live in schema `core`. Each module gets its own schema named after its
  module ID (`keyline_studio`, `agave_field`, …).
- Modules reach core data only through core repositories/service interfaces; core
  never reads private module tables.
- Shared identifiers (org, project, field, dataset, job, work-order, observation
  UUIDs) are the join currency across boundaries.
- Alembic migrations are isolated per owner (core + each module) with explicit
  ordering; cross-schema transactions must be explicit and rare.
- Guardrails: the module template ships schema-scoped metadata; `make module-check`
  (Phase 3) flags cross-schema references and forbidden imports; contract tests
  assert each module touches only its own schema.

## Consequences
A module's data can move to its own database by changing connection config and
replaying its migrations. Cost: some data is reachable only via service calls or
events instead of SQL joins — accepted as the price of modularity.

# ADR-0001: Modular monolith over microservices

Status: accepted · Date: 2026-07-19

## Context
Open Roots must be operable by a small team, deployable locally and in
low-connectivity environments, yet allow independent module development and later
extraction of modules into services.

## Decision
Build a modular monolith: one API service, one worker, one frontend shell. Boundaries
are enforced in-process — per-module Python packages, per-module PostgreSQL schemas,
communication through versioned events and public service interfaces only.

## Consequences
- One deployment unit; trivial local dev; no distributed-systems tax.
- Extraction path preserved: a module already owns its schema, its events are
  versioned, and transports (Redis, HTTP) hide behind interfaces.
- Requires active guardrails (`make module-check`, contract tests) since the
  compiler will not stop cross-boundary imports on its own.

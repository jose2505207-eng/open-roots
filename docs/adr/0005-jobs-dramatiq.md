# ADR-0005: Background jobs — Dramatiq on Redis behind a JobBackend interface

Status: accepted · Date: 2026-07-19

## Context
Photogrammetry, DTM generation, and terrain analysis are long-running, multi-stage,
retryable jobs. Candidates: Celery (powerful, operationally heavy, sprawling config),
RQ (simple, weaker retry/middleware story), Dramatiq (small surface, reliable
retries, middleware, Redis broker).

## Decision
Dramatiq with the Redis broker executes work. It is an implementation detail behind
our own `JobBackend` interface; the **source of truth for job state is PostgreSQL**
(`core.jobs`): status, stage, progress, refs, errors, parent/child, correlation IDs.
Pipelines are modeled as parent jobs with dependent children in our schema — not with
broker-specific canvas features.

## Consequences
Simple ops (Redis already present), dependable retries, and freedom to swap the
executor (e.g. Celery, or a per-module service) without touching job contracts or UI.
Progress reporting writes to PostgreSQL, so the jobs UI never depends on the broker.

# ADR-0003: Backend stack — FastAPI, SQLAlchemy 2, PostgreSQL/PostGIS, Redis, MinIO

Status: accepted · Date: 2026-07-19

## Context
The platform needs typed APIs with OpenAPI generation, first-class geospatial
storage, queues, and S3-compatible object storage — all open source, all runnable
on a laptop or a rural edge box.

## Decision
Python 3.12, FastAPI + Pydantic v2, SQLAlchemy 2 + Alembic, PostgreSQL 16 + PostGIS
(geometry storage, bbox/area computation, spatial indexes), Redis 7 (queues + event
transport), MinIO locally / any S3-compatible store in production, pytest,
OpenTelemetry-compatible observability, structlog JSON logging.

## Consequences
Single relational source of truth with real spatial capability; no vendor lock-in
(every component is open source and self-hostable); Alembic gives ordered,
per-schema migrations. GeoAlchemy2 is added in Phase 2 for geometry columns.

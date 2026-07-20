"""Shared column helpers and mixins for Open Roots core ORM models.

Portability decisions (D1): UUID primary keys are `String(36)` populated with
`uuid4` defaults so the same schema works unmodified on SQLite (tests, D2) and
PostgreSQL (Alembic target). JSON columns use the SQLAlchemy-generic `JSON`
type with a `JSONB` variant for PostgreSQL.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from openroots_api.db import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


def new_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(UTC)


class UUIDPrimaryKeyMixin:
    """A portable `String(36)` UUID primary key with a `uuid4` default."""

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)


class TraceabilityMixin:
    """Traceability columns required on every workflow object (decision D5).

    `created_by_type`/`created_by_id` identify the actor that caused the
    mutation (matches the event envelope's `actor` shape); `source_module`
    identifies the module (or "core") that originated the record;
    `correlation_id` threads the record to the request/event chain it belongs
    to so lineage is walkable end-to-end.
    """

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_by_type: Mapped[str] = mapped_column(String(32))
    created_by_id: Mapped[str] = mapped_column(String(36))
    source_module: Mapped[str] = mapped_column(String(64))
    correlation_id: Mapped[str] = mapped_column(String(36))


__all__ = ["Base", "JSONType", "TraceabilityMixin", "UUIDPrimaryKeyMixin", "new_uuid", "utcnow"]

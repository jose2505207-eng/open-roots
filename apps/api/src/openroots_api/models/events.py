"""Transactional outbox (D6) and the module-event inbox (idempotency, Slice B).

`EventOutbox` rows are written in the same transaction as the domain mutation
and audit record they describe. Dispatch to a transport is Phase 4 (ADR-0006);
rows are created and stay `pending` here.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from openroots_api.models.base import Base, JSONType, UUIDPrimaryKeyMixin, utcnow

EVENT_ENVELOPE_VERSION = "1.0"
EVENT_SOURCE = "open-roots"


def iso8601_z(value: datetime) -> str:
    """Render a datetime as UTC ISO8601 with a literal trailing `Z`."""
    aware = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return aware.astimezone(UTC).isoformat().replace("+00:00", "Z")


class EventOutbox(Base, UUIDPrimaryKeyMixin):
    """A pending platform event. `id` doubles as the envelope's `event_id`."""

    __tablename__ = "event_outbox"

    event_type: Mapped[str] = mapped_column(String(150), index=True)
    event_version: Mapped[str] = mapped_column(String(16), default=EVENT_ENVELOPE_VERSION)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    source: Mapped[str] = mapped_column(String(64), default=EVENT_SOURCE)
    source_version: Mapped[str] = mapped_column(String(32))

    installation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    field_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    actor_type: Mapped[str] = mapped_column(String(32))
    actor_id: Mapped[str] = mapped_column(String(36))

    correlation_id: Mapped[str] = mapped_column(String(36), index=True)
    causation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    data: Mapped[dict[str, Any]] = mapped_column(JSONType)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    def to_envelope(self) -> dict[str, Any]:
        """The wire-shape envelope (D3), field-for-field, for tests and dispatch."""
        return {
            "event_id": self.id,
            "event_type": self.event_type,
            "event_version": self.event_version,
            "occurred_at": iso8601_z(self.occurred_at),
            "source": self.source,
            "source_version": self.source_version,
            "installation_id": self.installation_id,
            "organization_id": self.organization_id,
            "project_id": self.project_id,
            "field_id": self.field_id,
            "actor": {"type": self.actor_type, "id": self.actor_id},
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "data": self.data,
        }


class ModuleEventInbox(Base, UUIDPrimaryKeyMixin):
    """Inbound module-webhook idempotency ledger (table in Slice A; dedup logic,
    signature verification, and event mapping land in Slice B, criterion B3).

    `status` distinguishes the three outcomes B3 requires: `stored` (accepted,
    no mapped handler for this event type), `processed` (a mapped handler ran
    successfully), `unmatched` (a mapped handler ran but the entity the event
    referred to — org/project/work order — could not be resolved; accepted
    with no error per B3, not an authorization or not-found failure).
    """

    __tablename__ = "module_event_inbox"

    event_id: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(150))
    source_module: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="stored")
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

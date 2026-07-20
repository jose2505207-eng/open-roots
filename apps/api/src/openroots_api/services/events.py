"""Shared helper for the transactional-outbox invariant (D6, invariant 3).

Every domain mutation in `services.workflow` calls `record_mutation` once per
logical event to add both the audit record and the outbox event to the active
session. Neither row is committed here: the caller adds the domain mutation
itself plus every `record_mutation` call to the same `Session` and commits
once, so the mutation, its audit trail, and its outbox event either all land
together or none of them do.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from openroots_api import CORE_API_VERSION
from openroots_api.actor import ActorContext
from openroots_api.models.base import utcnow
from openroots_api.models.events import EVENT_ENVELOPE_VERSION, EVENT_SOURCE, EventOutbox
from openroots_api.models.workflow import AuditRecord


def record_mutation(
    session: Session,
    *,
    entity_type: str,
    entity_id: str,
    action: str,
    event_type: str,
    actor: ActorContext,
    organization_id: str,
    correlation_id: str,
    data: dict[str, Any],
    source_module: str,
    project_id: str | None = None,
    field_id: str | None = None,
    installation_id: str | None = None,
    causation_id: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    context: dict[str, Any] | None = None,
    occurred_at: datetime | None = None,
) -> tuple[AuditRecord, EventOutbox]:
    when = occurred_at or utcnow()

    audit = AuditRecord(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        actor_type=actor.type.value,
        actor_id=actor.id,
        organization_id=organization_id,
        source_module=source_module,
        correlation_id=correlation_id,
        occurred_at=when,
        before=before,
        after=after,
        context=context,
    )
    session.add(audit)

    event = EventOutbox(
        event_type=event_type,
        event_version=EVENT_ENVELOPE_VERSION,
        occurred_at=when,
        source=EVENT_SOURCE,
        source_version=CORE_API_VERSION,
        installation_id=installation_id,
        organization_id=organization_id,
        project_id=project_id,
        field_id=field_id,
        actor_type=actor.type.value,
        actor_id=actor.id,
        correlation_id=correlation_id,
        causation_id=causation_id,
        data=data,
        status="pending",
    )
    session.add(event)

    return audit, event

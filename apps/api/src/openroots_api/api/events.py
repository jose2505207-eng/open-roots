"""Read-only outbox/audit event listing (B2). Serialized via
`EventOutbox.to_envelope()` — the same D3 envelope shape used everywhere
else — and org-scoped (B1), filterable by an `event_type` prefix."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.auth import RequestActor, get_current_actor
from openroots_api.db import get_session
from openroots_api.models.events import EventOutbox

router = APIRouter(prefix="/events", tags=["events"])


@router.get("")
def list_events(
    event_type_prefix: str | None = None,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> list[dict[str, Any]]:
    stmt = select(EventOutbox).where(EventOutbox.organization_id == request_actor.organization_id)
    if event_type_prefix is not None:
        stmt = stmt.where(EventOutbox.event_type.startswith(event_type_prefix))
    stmt = stmt.order_by(EventOutbox.created_at.desc())
    events = session.scalars(stmt).all()
    return [event.to_envelope() for event in events]


__all__ = ["router"]

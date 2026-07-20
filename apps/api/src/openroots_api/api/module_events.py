"""Module webhook ingestion (B3): POST /api/v1/module-events.

The raw body is parsed and validated as a `ModuleEventEnvelope` *first* so the
envelope's own `source` field can be resolved to exactly one entry in
`Settings.module_webhook_secrets`; the signature (either style, documented in
`openroots_api.webhooks`) is then verified against that single secret, still
computed over the raw request bytes (not the parsed/re-serialized form). An
unknown `source` — or one with no configured secret — is rejected before any
signature check, and a signature that verifies under a *different* module's
secret than the one the envelope claims is rejected too: knowing one module's
secret must never be enough to forge events on another module's behalf.
Idempotency is enforced by `module_event_inbox.event_id` — a duplicate
`event_id` short-circuits to `{"status": "duplicate"}` without reprocessing.

Two event types are currently mapped onto platform workflow actions (the
acting identity is a service actor, `ActorContext(type=service, id=<source>)`
— a service actor still cannot approve/reject/request-changes on a proposal,
per D4/A6, unweakened here):

* `keyline.recommendation.submitted` / `keyline.analysis.completed` -> create
  a proposal and immediately submit it for review.
* `agave.work_order.completed` -> resolve the platform work order by
  `data.external_workflow_id` and complete it.

Any other event type is accepted and stored with no further action
(`status: "stored"`). If a mapped event's referenced entity (organization,
project, work order) cannot be resolved, the inbox row is marked
`"unmatched"` and the response is still a plain 202 — an unmatched webhook is
not a client error.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.actor import ActorContext, ActorType
from openroots_api.api.schemas import ModuleEventEnvelope
from openroots_api.config import Settings, get_settings
from openroots_api.db import get_session
from openroots_api.models.base import utcnow
from openroots_api.models.events import ModuleEventInbox
from openroots_api.models.geo import Project
from openroots_api.models.identity import Organization
from openroots_api.models.workflow import WorkOrder
from openroots_api.services import workflow
from openroots_api.services.errors import DomainError
from openroots_api.webhooks import verify_webhook_signature

router = APIRouter(tags=["module-events"])

KEYLINE_PROPOSAL_EVENT_TYPES = frozenset(
    {"keyline.recommendation.submitted", "keyline.analysis.completed"}
)
AGAVE_WORK_ORDER_COMPLETED_EVENT_TYPE = "agave.work_order.completed"
KEYLINE_SOURCE_MODULE = "keyline-studio"
AGAVE_SOURCE_MODULE = "agave-field"


def _handle_keyline_proposal_event(
    session: Session, envelope: ModuleEventEnvelope, inbox: ModuleEventInbox, actor: ActorContext
) -> None:
    organization = session.get(Organization, envelope.organization_id)
    project = session.get(Project, envelope.project_id) if envelope.project_id else None
    if (
        organization is None
        or project is None
        or project.organization_id != envelope.organization_id
    ):
        inbox.status = "unmatched"
        inbox.processed_at = utcnow()
        session.commit()
        return

    title = str(
        envelope.data.get("title") or envelope.data.get("recommendation") or envelope.event_type
    )
    description = envelope.data.get("description")

    proposal = workflow.create_proposal(
        session,
        actor=actor,
        organization_id=envelope.organization_id,
        project_id=envelope.project_id or "",
        field_id=envelope.field_id,
        title=title,
        description=str(description) if description is not None else None,
        data=envelope.data,
        correlation_id=envelope.correlation_id,
        source_module=KEYLINE_SOURCE_MODULE,
    )
    workflow.submit_for_review(
        session,
        proposal_id=proposal.id,
        actor=actor,
        correlation_id=envelope.correlation_id,
        source_module=KEYLINE_SOURCE_MODULE,
    )
    inbox.status = "processed"
    inbox.processed_at = utcnow()
    session.commit()


def _handle_agave_work_order_completed(
    session: Session, envelope: ModuleEventEnvelope, inbox: ModuleEventInbox, actor: ActorContext
) -> None:
    external_workflow_id = envelope.data.get("external_workflow_id")
    work_order = session.get(WorkOrder, external_workflow_id) if external_workflow_id else None
    if work_order is None or work_order.organization_id != envelope.organization_id:
        inbox.status = "unmatched"
        inbox.processed_at = utcnow()
        session.commit()
        return

    try:
        workflow.complete_work_order(
            session,
            work_order_id=work_order.id,
            actor=actor,
            correlation_id=envelope.correlation_id,
            source_module=AGAVE_SOURCE_MODULE,
        )
    except DomainError:
        inbox.status = "unmatched"
        inbox.processed_at = utcnow()
        session.commit()
        return

    inbox.status = "processed"
    inbox.processed_at = utcnow()
    session.commit()


@router.post("/module-events", status_code=202)
async def ingest_module_event(
    request: Request,
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    raw_body = await request.body()

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="invalid JSON body") from exc

    try:
        envelope = ModuleEventEnvelope.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    secret = settings.module_webhook_secrets.get(envelope.source)
    if secret is None:
        raise HTTPException(status_code=401, detail="unknown module source")

    verify_webhook_signature(raw_body, request.headers, secret)

    existing = session.scalars(
        select(ModuleEventInbox).where(ModuleEventInbox.event_id == envelope.event_id)
    ).one_or_none()
    if existing is not None:
        return {"status": "duplicate", "event_id": envelope.event_id}

    inbox = ModuleEventInbox(
        event_id=envelope.event_id,
        event_type=envelope.event_type,
        source_module=envelope.source,
        status="stored",
        payload=payload,
    )
    session.add(inbox)
    session.flush()

    actor = ActorContext(type=ActorType.SERVICE, id=envelope.source)

    if envelope.event_type in KEYLINE_PROPOSAL_EVENT_TYPES:
        _handle_keyline_proposal_event(session, envelope, inbox, actor)
    elif envelope.event_type == AGAVE_WORK_ORDER_COMPLETED_EVENT_TYPE:
        _handle_agave_work_order_completed(session, envelope, inbox, actor)
    else:
        inbox.processed_at = utcnow()
        session.commit()

    return {"status": inbox.status, "event_id": envelope.event_id}


__all__ = ["router"]

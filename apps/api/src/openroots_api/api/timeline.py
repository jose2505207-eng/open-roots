"""Field lineage timeline (B2): every observation, proposal (+ review),
work order, evidence item, and learning record for a field, ordered by when
it happened. Org-scoped (B1): a field in another org is a 404."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.api.scoping import get_or_404
from openroots_api.auth import RequestActor, get_current_actor
from openroots_api.db import get_session
from openroots_api.models.events import iso8601_z
from openroots_api.models.geo import Field
from openroots_api.models.workflow import (
    EvidenceItem,
    LearningRecord,
    Observation,
    Proposal,
    WorkOrder,
)

router = APIRouter(prefix="/fields", tags=["timeline"])


@router.get("/{field_id}/timeline")
def get_field_timeline(
    field_id: str,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    field = get_or_404(session, Field, field_id, organization_id=request_actor.organization_id)

    entries: list[dict[str, Any]] = []

    observations = session.scalars(
        select(Observation).where(
            Observation.field_id == field.id,
            Observation.organization_id == request_actor.organization_id,
        )
    ).all()
    for observation in observations:
        entries.append(
            {
                "entry_type": "observation",
                "entity_id": observation.id,
                "occurred_at": iso8601_z(observation.recorded_at),
                "summary": {
                    "observation_type": observation.observation_type,
                    "notes": observation.notes,
                },
            }
        )

    proposals = session.scalars(
        select(Proposal).where(
            Proposal.field_id == field.id,
            Proposal.organization_id == request_actor.organization_id,
        )
    ).all()
    for proposal in proposals:
        entries.append(
            {
                "entry_type": "proposal",
                "entity_id": proposal.id,
                "occurred_at": iso8601_z(proposal.created_at),
                "summary": {"title": proposal.title, "status": proposal.status},
            }
        )
        if proposal.reviewed_at is not None:
            entries.append(
                {
                    "entry_type": "proposal_review",
                    "entity_id": proposal.id,
                    "occurred_at": iso8601_z(proposal.reviewed_at),
                    "summary": {
                        "status": proposal.status,
                        "reviewed_by_type": proposal.reviewed_by_type,
                        "reviewed_by_id": proposal.reviewed_by_id,
                        "review_notes": proposal.review_notes,
                    },
                }
            )

    work_orders = session.scalars(
        select(WorkOrder).where(
            WorkOrder.field_id == field.id,
            WorkOrder.organization_id == request_actor.organization_id,
        )
    ).all()
    for work_order in work_orders:
        entries.append(
            {
                "entry_type": "work_order",
                "entity_id": work_order.id,
                "occurred_at": iso8601_z(work_order.created_at),
                "summary": {
                    "title": work_order.title,
                    "status": work_order.status,
                    "proposal_id": work_order.proposal_id,
                },
            }
        )

    work_order_ids = [w.id for w in work_orders]
    if work_order_ids:
        evidence_items = session.scalars(
            select(EvidenceItem).where(EvidenceItem.work_order_id.in_(work_order_ids))
        ).all()
        for evidence in evidence_items:
            entries.append(
                {
                    "entry_type": "evidence",
                    "entity_id": evidence.id,
                    "occurred_at": iso8601_z(evidence.created_at),
                    "summary": {
                        "evidence_type": evidence.evidence_type,
                        "work_order_id": evidence.work_order_id,
                    },
                }
            )

        learning_records = session.scalars(
            select(LearningRecord).where(LearningRecord.work_order_id.in_(work_order_ids))
        ).all()
        for learning in learning_records:
            entries.append(
                {
                    "entry_type": "learning",
                    "entity_id": learning.id,
                    "occurred_at": iso8601_z(learning.created_at),
                    "summary": {
                        "summary": learning.summary,
                        "outcome": learning.outcome,
                        "work_order_id": learning.work_order_id,
                    },
                }
            )

    entries.sort(key=lambda entry: str(entry["occurred_at"]))
    return {"field_id": field.id, "entries": entries}


__all__ = ["router"]

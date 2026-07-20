"""Work-order endpoints (B2): get, list, complete, evidence, learning.
Every query org-scoped (B1); org ownership is checked here, before the
service layer ever sees a work-order id (cross-org access is a 404)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.api.errors import domain_error_to_http
from openroots_api.api.schemas import EvidenceCreate, LearningCreate, WorkOrderComplete
from openroots_api.api.scoping import get_or_404
from openroots_api.api.serializers import (
    serialize_evidence,
    serialize_learning,
    serialize_work_order,
)
from openroots_api.auth import RequestActor, get_current_actor
from openroots_api.db import get_session
from openroots_api.models.workflow import WorkOrder
from openroots_api.services import workflow
from openroots_api.services.errors import DomainError

router = APIRouter(prefix="/work-orders", tags=["work-orders"])


@router.get("/{work_order_id}")
def get_work_order(
    work_order_id: str,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    work_order = get_or_404(
        session, WorkOrder, work_order_id, organization_id=request_actor.organization_id
    )
    return serialize_work_order(work_order)


@router.get("")
def list_work_orders(
    project_id: str | None = None,
    field_id: str | None = None,
    status: str | None = None,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> list[dict[str, Any]]:
    stmt = select(WorkOrder).where(WorkOrder.organization_id == request_actor.organization_id)
    if project_id is not None:
        stmt = stmt.where(WorkOrder.project_id == project_id)
    if field_id is not None:
        stmt = stmt.where(WorkOrder.field_id == field_id)
    if status is not None:
        stmt = stmt.where(WorkOrder.status == status)
    stmt = stmt.order_by(WorkOrder.created_at.desc())
    work_orders = session.scalars(stmt).all()
    return [serialize_work_order(w) for w in work_orders]


@router.post("/{work_order_id}/complete")
def complete_work_order(
    work_order_id: str,
    body: WorkOrderComplete,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, WorkOrder, work_order_id, organization_id=request_actor.organization_id)
    try:
        work_order = workflow.complete_work_order(
            session,
            work_order_id=work_order_id,
            actor=request_actor.actor,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_work_order(work_order)


@router.post("/{work_order_id}/evidence", status_code=201)
def record_evidence(
    work_order_id: str,
    body: EvidenceCreate,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, WorkOrder, work_order_id, organization_id=request_actor.organization_id)
    try:
        evidence = workflow.record_evidence(
            session,
            work_order_id=work_order_id,
            actor=request_actor.actor,
            evidence_type=body.evidence_type,
            data=body.data,
            notes=body.notes,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_evidence(evidence)


@router.post("/{work_order_id}/learning", status_code=201)
def record_learning(
    work_order_id: str,
    body: LearningCreate,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, WorkOrder, work_order_id, organization_id=request_actor.organization_id)
    try:
        learning = workflow.record_learning(
            session,
            work_order_id=work_order_id,
            actor=request_actor.actor,
            summary=body.summary,
            data=body.data,
            outcome=body.outcome,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_learning(learning)


__all__ = ["router"]

"""Proposal endpoints (B2): create, get, list, submit, approve, reject,
request-changes. Every query org-scoped (B1); org ownership is checked here,
before the service layer ever sees a proposal id, so cross-org access is a
404 (never a 403 — see `api.errors`)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.api.errors import domain_error_to_http
from openroots_api.api.schemas import (
    ProposalApprove,
    ProposalCreate,
    ProposalReject,
    ProposalRequestChanges,
    ProposalSubmit,
)
from openroots_api.api.scoping import get_or_404
from openroots_api.api.serializers import serialize_proposal, serialize_work_order
from openroots_api.auth import RequestActor, get_current_actor
from openroots_api.db import get_session
from openroots_api.models.workflow import Proposal
from openroots_api.services import workflow
from openroots_api.services.errors import DomainError

router = APIRouter(prefix="/proposals", tags=["proposals"])


@router.post("", status_code=201)
def create_proposal(
    body: ProposalCreate,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    proposal = workflow.create_proposal(
        session,
        actor=request_actor.actor,
        organization_id=request_actor.organization_id,
        project_id=body.project_id,
        field_id=body.field_id,
        observation_id=body.observation_id,
        title=body.title,
        description=body.description,
        data=body.data,
        correlation_id=body.correlation_id or str(uuid.uuid4()),
    )
    return serialize_proposal(proposal)


@router.get("/{proposal_id}")
def get_proposal(
    proposal_id: str,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    proposal = get_or_404(
        session, Proposal, proposal_id, organization_id=request_actor.organization_id
    )
    return serialize_proposal(proposal)


@router.get("")
def list_proposals(
    project_id: str | None = None,
    field_id: str | None = None,
    status: str | None = None,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> list[dict[str, Any]]:
    stmt = select(Proposal).where(Proposal.organization_id == request_actor.organization_id)
    if project_id is not None:
        stmt = stmt.where(Proposal.project_id == project_id)
    if field_id is not None:
        stmt = stmt.where(Proposal.field_id == field_id)
    if status is not None:
        stmt = stmt.where(Proposal.status == status)
    stmt = stmt.order_by(Proposal.created_at.desc())
    proposals = session.scalars(stmt).all()
    return [serialize_proposal(p) for p in proposals]


@router.post("/{proposal_id}/submit")
def submit_proposal(
    proposal_id: str,
    body: ProposalSubmit,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, Proposal, proposal_id, organization_id=request_actor.organization_id)
    try:
        proposal = workflow.submit_for_review(
            session,
            proposal_id=proposal_id,
            actor=request_actor.actor,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_proposal(proposal)


@router.post("/{proposal_id}/approve")
def approve_proposal(
    proposal_id: str,
    body: ProposalApprove,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, Proposal, proposal_id, organization_id=request_actor.organization_id)
    try:
        work_order = workflow.approve_proposal(
            session,
            proposal_id=proposal_id,
            actor=request_actor.actor,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
            title=body.title,
            description=body.description,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_work_order(work_order)


@router.post("/{proposal_id}/reject")
def reject_proposal(
    proposal_id: str,
    body: ProposalReject,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, Proposal, proposal_id, organization_id=request_actor.organization_id)
    try:
        proposal = workflow.reject_proposal(
            session,
            proposal_id=proposal_id,
            actor=request_actor.actor,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
            reason=body.reason,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_proposal(proposal)


@router.post("/{proposal_id}/request-changes")
def request_changes(
    proposal_id: str,
    body: ProposalRequestChanges,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    get_or_404(session, Proposal, proposal_id, organization_id=request_actor.organization_id)
    try:
        proposal = workflow.request_changes(
            session,
            proposal_id=proposal_id,
            actor=request_actor.actor,
            correlation_id=body.correlation_id or str(uuid.uuid4()),
            notes=body.notes,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return serialize_proposal(proposal)


__all__ = ["router"]

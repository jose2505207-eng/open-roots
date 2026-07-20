"""Invariant 1 / D4: only a user with role admin|reviewer may approve, reject, or
request changes on a proposal. Service actors (and plain members) are rejected."""

from __future__ import annotations

import uuid

import pytest
from openroots_api.actor import ActorContext
from openroots_api.models import Field, Organization, Project
from openroots_api.services import workflow
from openroots_api.services.errors import AuthorizationError
from sqlalchemy.orm import Session


def _pending_proposal_id(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> str:
    proposal = workflow.create_proposal(
        db_session,
        actor=reviewer_actor,
        organization_id=organization.id,
        project_id=project.id,
        field_id=field.id,
        title="Apply cover crop",
        data={"recommendation": "cover_crop"},
        correlation_id=str(uuid.uuid4()),
    )
    workflow.submit_for_review(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    return proposal.id


def test_service_actor_cannot_approve(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
    service_actor: ActorContext,
) -> None:
    proposal_id = _pending_proposal_id(db_session, organization, project, field, reviewer_actor)
    with pytest.raises(AuthorizationError):
        workflow.approve_proposal(
            db_session,
            proposal_id=proposal_id,
            actor=service_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_service_actor_cannot_reject(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
    service_actor: ActorContext,
) -> None:
    proposal_id = _pending_proposal_id(db_session, organization, project, field, reviewer_actor)
    with pytest.raises(AuthorizationError):
        workflow.reject_proposal(
            db_session,
            proposal_id=proposal_id,
            actor=service_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_service_actor_cannot_request_changes(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
    service_actor: ActorContext,
) -> None:
    proposal_id = _pending_proposal_id(db_session, organization, project, field, reviewer_actor)
    with pytest.raises(AuthorizationError):
        workflow.request_changes(
            db_session,
            proposal_id=proposal_id,
            actor=service_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_plain_member_cannot_approve(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
    member_actor: ActorContext,
) -> None:
    proposal_id = _pending_proposal_id(db_session, organization, project, field, reviewer_actor)
    with pytest.raises(AuthorizationError):
        workflow.approve_proposal(
            db_session,
            proposal_id=proposal_id,
            actor=member_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_admin_can_approve(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
    admin_actor: ActorContext,
) -> None:
    proposal_id = _pending_proposal_id(db_session, organization, project, field, reviewer_actor)
    work_order = workflow.approve_proposal(
        db_session, proposal_id=proposal_id, actor=admin_actor, correlation_id=str(uuid.uuid4())
    )
    assert work_order.proposal_id == proposal_id

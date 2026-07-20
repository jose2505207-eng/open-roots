"""A4/A5: proposal and work-order state machines; invalid transitions raise."""

from __future__ import annotations

import uuid

import pytest
from openroots_api.actor import ActorContext
from openroots_api.models import Field, Organization, Project, ProposalStatus, WorkOrderStatus
from openroots_api.services import workflow
from openroots_api.services.errors import InvalidStateTransitionError
from sqlalchemy.orm import Session


def _make_proposal(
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
    assert proposal.status == ProposalStatus.DRAFT.value
    return proposal.id


def test_draft_to_pending_review(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    proposal_id = _make_proposal(db_session, organization, project, field, reviewer_actor)
    proposal = workflow.submit_for_review(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    assert proposal.status == ProposalStatus.PENDING_REVIEW.value


def test_cannot_approve_a_draft_proposal(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    proposal_id = _make_proposal(db_session, organization, project, field, reviewer_actor)
    with pytest.raises(InvalidStateTransitionError):
        workflow.approve_proposal(
            db_session,
            proposal_id=proposal_id,
            actor=reviewer_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_changes_requested_can_be_resubmitted(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    proposal_id = _make_proposal(db_session, organization, project, field, reviewer_actor)
    workflow.submit_for_review(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    proposal = workflow.request_changes(
        db_session,
        proposal_id=proposal_id,
        actor=reviewer_actor,
        correlation_id=str(uuid.uuid4()),
        notes="add a soil test",
    )
    assert proposal.status == ProposalStatus.CHANGES_REQUESTED.value

    proposal = workflow.submit_for_review(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    assert proposal.status == ProposalStatus.PENDING_REVIEW.value


def test_approved_is_terminal(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    proposal_id = _make_proposal(db_session, organization, project, field, reviewer_actor)
    workflow.submit_for_review(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    workflow.approve_proposal(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    with pytest.raises(InvalidStateTransitionError):
        workflow.reject_proposal(
            db_session,
            proposal_id=proposal_id,
            actor=reviewer_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_rejected_is_terminal(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    proposal_id = _make_proposal(db_session, organization, project, field, reviewer_actor)
    workflow.submit_for_review(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    workflow.reject_proposal(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    with pytest.raises(InvalidStateTransitionError):
        workflow.submit_for_review(
            db_session,
            proposal_id=proposal_id,
            actor=reviewer_actor,
            correlation_id=str(uuid.uuid4()),
        )


def test_work_order_can_be_completed_and_then_is_terminal(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    proposal_id = _make_proposal(db_session, organization, project, field, reviewer_actor)
    workflow.submit_for_review(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    work_order = workflow.approve_proposal(
        db_session, proposal_id=proposal_id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    assert work_order.status == WorkOrderStatus.REQUESTED.value

    work_order = workflow.complete_work_order(
        db_session,
        work_order_id=work_order.id,
        actor=reviewer_actor,
        correlation_id=str(uuid.uuid4()),
    )
    assert work_order.status == WorkOrderStatus.COMPLETED.value

    # completed is terminal (A5).
    with pytest.raises(InvalidStateTransitionError):
        workflow.complete_work_order(
            db_session,
            work_order_id=work_order.id,
            actor=reviewer_actor,
            correlation_id=str(uuid.uuid4()),
        )

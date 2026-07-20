"""Invariant 3 / D6: every domain mutation writes its audit record and its
outbox event in the same transaction. No mutation without an event, no event
without the mutation committing."""

from __future__ import annotations

import uuid

import pytest
from openroots_api.actor import ActorContext
from openroots_api.models import AuditRecord, EventOutbox, Field, Observation, Organization, Project
from openroots_api.services import workflow
from openroots_api.services.errors import InvalidStateTransitionError
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def _counts(session: Session) -> tuple[int, int]:
    audits = session.scalar(select(func.count()).select_from(AuditRecord)) or 0
    events = session.scalar(select(func.count()).select_from(EventOutbox)) or 0
    return audits, events


def test_observation_creation_writes_audit_and_event_together(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    before_audits, before_events = _counts(db_session)

    observation = workflow.create_observation(
        db_session,
        actor=reviewer_actor,
        organization_id=organization.id,
        project_id=project.id,
        field_id=field.id,
        observation_type="soil_moisture",
        data={"value": 42},
        correlation_id=str(uuid.uuid4()),
    )

    after_audits, after_events = _counts(db_session)
    assert after_audits == before_audits + 1
    assert after_events == before_events + 1

    audit = db_session.scalars(
        select(AuditRecord).where(AuditRecord.entity_id == observation.id)
    ).one()
    event = db_session.scalars(
        select(EventOutbox).where(EventOutbox.event_type == "openroots.observation.created")
    ).one()
    assert audit.action == "observation.created"
    assert audit.correlation_id == event.correlation_id
    assert audit.organization_id == organization.id


def test_failed_transition_writes_neither_audit_nor_event(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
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
    before_audits, before_events = _counts(db_session)

    # A draft proposal cannot be approved directly (must go through pending_review).
    with pytest.raises(InvalidStateTransitionError):
        workflow.approve_proposal(
            db_session,
            proposal_id=proposal.id,
            actor=reviewer_actor,
            correlation_id=str(uuid.uuid4()),
        )

    after_audits, after_events = _counts(db_session)
    assert after_audits == before_audits
    assert after_events == before_events


def test_approve_proposal_writes_both_proposal_and_work_order_mutations(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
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
    before_audits, before_events = _counts(db_session)

    work_order = workflow.approve_proposal(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )

    after_audits, after_events = _counts(db_session)
    # proposal.approved + work_order.requested = two audit rows, two outbox events.
    assert after_audits == before_audits + 2
    assert after_events == before_events + 2
    assert work_order.proposal_id == proposal.id

    audits = db_session.scalars(
        select(AuditRecord).where(AuditRecord.correlation_id == work_order.correlation_id)
    ).all()
    assert len(audits) == 2
    assert all(audit.organization_id == organization.id for audit in audits)


def test_commit_failure_rolls_back_domain_audit_and_outbox_rows(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A commit failure *after* the domain row and its `record_mutation` rows
    have been added to the session must roll back all of them together — no
    partial write of the domain row, the audit record, or the outbox event."""
    before_audits, before_events = _counts(db_session)
    before_observations = db_session.scalar(select(func.count()).select_from(Observation)) or 0

    original_commit = db_session.commit
    call_count = 0

    def failing_commit() -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            # Simulate what a real failed commit does: the transaction is
            # unusable and must be rolled back before the session can be used
            # again, discarding every uncommitted row added so far.
            db_session.rollback()
            raise RuntimeError("simulated commit failure")
        original_commit()

    monkeypatch.setattr(db_session, "commit", failing_commit)

    with pytest.raises(RuntimeError, match="simulated commit failure"):
        workflow.create_observation(
            db_session,
            actor=reviewer_actor,
            organization_id=organization.id,
            project_id=project.id,
            field_id=field.id,
            observation_type="soil_moisture",
            data={"value": 7},
            correlation_id=str(uuid.uuid4()),
        )

    monkeypatch.setattr(db_session, "commit", original_commit)

    after_audits, after_events = _counts(db_session)
    after_observations = db_session.scalar(select(func.count()).select_from(Observation)) or 0

    assert after_audits == before_audits
    assert after_events == before_events
    assert after_observations == before_observations

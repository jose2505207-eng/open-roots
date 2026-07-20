"""D3: outbox events use the platform envelope, field-for-field."""

from __future__ import annotations

import uuid

from openroots_api.actor import ActorContext
from openroots_api.models import EventOutbox, Field, Organization, Project
from openroots_api.services import workflow
from sqlalchemy import select
from sqlalchemy.orm import Session

ENVELOPE_FIELDS = {
    "event_id",
    "event_type",
    "event_version",
    "occurred_at",
    "source",
    "source_version",
    "installation_id",
    "organization_id",
    "project_id",
    "field_id",
    "actor",
    "correlation_id",
    "causation_id",
    "data",
}


def test_observation_created_envelope_shape(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    correlation_id = str(uuid.uuid4())
    workflow.create_observation(
        db_session,
        actor=reviewer_actor,
        organization_id=organization.id,
        project_id=project.id,
        field_id=field.id,
        observation_type="soil_moisture",
        data={"value": 42},
        correlation_id=correlation_id,
    )

    event = db_session.scalars(
        select(EventOutbox).where(EventOutbox.event_type == "openroots.observation.created")
    ).one()
    envelope = event.to_envelope()

    assert set(envelope.keys()) == ENVELOPE_FIELDS
    assert envelope["event_type"] == "openroots.observation.created"
    assert envelope["event_version"] == "1.0"
    assert envelope["source"] == "open-roots"
    assert envelope["occurred_at"].endswith("Z")
    assert envelope["organization_id"] == organization.id
    assert envelope["project_id"] == project.id
    assert envelope["field_id"] == field.id
    assert envelope["correlation_id"] == correlation_id
    assert envelope["causation_id"] is None
    assert envelope["actor"] == {"type": "user", "id": reviewer_actor.id}
    assert envelope["data"]["observation_type"] == "soil_moisture"


def test_work_order_requested_causation_links_to_proposal_approved(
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
    workflow.approve_proposal(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )

    approved_event = db_session.scalars(
        select(EventOutbox).where(EventOutbox.event_type == "openroots.proposal.approved")
    ).one()
    requested_event = db_session.scalars(
        select(EventOutbox).where(EventOutbox.event_type == "openroots.work_order.requested")
    ).one()

    assert requested_event.to_envelope()["causation_id"] == approved_event.id

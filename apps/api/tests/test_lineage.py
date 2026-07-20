"""A9: full happy-path lineage — observation -> proposal -> approve -> work
order -> evidence -> learning — with parent FKs walkable end-to-end."""

from __future__ import annotations

import uuid

from openroots_api.actor import ActorContext
from openroots_api.models import Field, Organization, Project, ProposalStatus, WorkOrderStatus
from openroots_api.services import workflow
from sqlalchemy.orm import Session


def test_full_lineage_is_walkable_end_to_end(
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: ActorContext,
) -> None:
    correlation_id = str(uuid.uuid4())

    observation = workflow.create_observation(
        db_session,
        actor=reviewer_actor,
        organization_id=organization.id,
        project_id=project.id,
        field_id=field.id,
        observation_type="soil_moisture",
        data={"value": 12},
        correlation_id=correlation_id,
    )

    proposal = workflow.create_proposal(
        db_session,
        actor=reviewer_actor,
        organization_id=organization.id,
        project_id=project.id,
        field_id=field.id,
        observation_id=observation.id,
        title="Irrigate field 1",
        data={"recommendation": "irrigate"},
        correlation_id=correlation_id,
    )
    assert proposal.observation_id == observation.id

    workflow.submit_for_review(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=correlation_id
    )

    work_order = workflow.approve_proposal(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=correlation_id
    )
    assert work_order.proposal_id == proposal.id
    assert work_order.status == WorkOrderStatus.REQUESTED.value

    evidence = workflow.record_evidence(
        db_session,
        work_order_id=work_order.id,
        actor=reviewer_actor,
        evidence_type="photo",
        data={"url": "https://example.com/irrigated.jpg"},
        correlation_id=correlation_id,
    )
    assert evidence.work_order_id == work_order.id

    workflow.complete_work_order(
        db_session, work_order_id=work_order.id, actor=reviewer_actor, correlation_id=correlation_id
    )

    learning = workflow.record_learning(
        db_session,
        work_order_id=work_order.id,
        actor=reviewer_actor,
        summary="Irrigation resolved the soil-moisture deficit",
        data={"before": 12, "after": 38},
        correlation_id=correlation_id,
        outcome="successful",
    )
    assert learning.work_order_id == work_order.id

    # Walk the lineage back up from the learning record, parent FK by parent FK.
    db_session.refresh(work_order)
    assert work_order.status == WorkOrderStatus.COMPLETED.value

    reloaded_proposal = db_session.get(type(proposal), work_order.proposal_id)
    assert reloaded_proposal is not None
    assert reloaded_proposal.status == ProposalStatus.APPROVED.value
    assert reloaded_proposal.observation_id == observation.id

    reloaded_observation = db_session.get(type(observation), reloaded_proposal.observation_id)
    assert reloaded_observation is not None
    assert reloaded_observation.id == observation.id
    assert reloaded_observation.project_id == project.id
    assert reloaded_observation.field_id == field.id

    # Every workflow object in the chain shares the traceability trail (D5).
    for obj in (observation, proposal, work_order, evidence, learning):
        assert obj.correlation_id == correlation_id
        assert obj.created_by_type == "user"
        assert obj.created_by_id == reviewer_actor.id
        assert obj.source_module == "core"

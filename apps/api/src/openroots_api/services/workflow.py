"""The Observe -> Propose -> Review -> Act -> Learn workflow service layer (A6).

Every mutation here follows the same shape: mutate/construct the domain
row(s), call `record_mutation` for each canonical event (A7) to add the audit
record + outbox event to the session, then commit exactly once. That single
commit is what makes the domain mutation, its audit trail, and its outbox
event transactional (D6, invariant 3).

`WorkOrder` rows are constructed nowhere except `approve_proposal` (invariant
2, D4): there is no other function in this module, or anywhere else, that
builds one.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from openroots_api.actor import REVIEW_ROLES, ActorContext, ActorType
from openroots_api.models.base import utcnow
from openroots_api.models.workflow import (
    PROPOSAL_TRANSITIONS,
    WORK_ORDER_TRANSITIONS,
    EvidenceItem,
    LearningRecord,
    Observation,
    Proposal,
    ProposalStatus,
    WorkOrder,
    WorkOrderStatus,
)
from openroots_api.services.errors import (
    AuthorizationError,
    InvalidStateTransitionError,
    NotFoundError,
)
from openroots_api.services.events import record_mutation

DEFAULT_SOURCE_MODULE = "core"


def _require_reviewer(actor: ActorContext) -> None:
    """Human-review gate (D4, invariant 1): only a user with an admin/reviewer
    membership role may approve, reject, or request changes on a proposal."""
    if actor.type is not ActorType.USER or actor.role not in REVIEW_ROLES:
        role = actor.role.value if actor.role is not None else None
        raise AuthorizationError(
            f"actor type={actor.type.value!r} role={role!r} is not permitted to review proposals"
        )


def _get_proposal(session: Session, proposal_id: str) -> Proposal:
    proposal = session.get(Proposal, proposal_id)
    if proposal is None:
        raise NotFoundError(f"proposal {proposal_id!r} not found")
    return proposal


def _get_work_order(session: Session, work_order_id: str) -> WorkOrder:
    work_order = session.get(WorkOrder, work_order_id)
    if work_order is None:
        raise NotFoundError(f"work order {work_order_id!r} not found")
    return work_order


def _transition_proposal(proposal: Proposal, to_status: ProposalStatus) -> None:
    current = ProposalStatus(proposal.status)
    if to_status not in PROPOSAL_TRANSITIONS[current]:
        raise InvalidStateTransitionError(
            f"cannot transition proposal from {current.value!r} to {to_status.value!r}"
        )
    proposal.status = to_status.value


def _transition_work_order(work_order: WorkOrder, to_status: WorkOrderStatus) -> None:
    current = WorkOrderStatus(work_order.status)
    if to_status not in WORK_ORDER_TRANSITIONS[current]:
        raise InvalidStateTransitionError(
            f"cannot transition work order from {current.value!r} to {to_status.value!r}"
        )
    work_order.status = to_status.value


def _proposal_payload(proposal: Proposal) -> dict[str, Any]:
    return {
        "proposal_id": proposal.id,
        "organization_id": proposal.organization_id,
        "project_id": proposal.project_id,
        "field_id": proposal.field_id,
        "observation_id": proposal.observation_id,
        "title": proposal.title,
        "status": proposal.status,
        "data": proposal.data,
    }


def create_observation(
    session: Session,
    *,
    actor: ActorContext,
    organization_id: str,
    project_id: str,
    observation_type: str,
    data: dict[str, Any],
    correlation_id: str,
    field_id: str | None = None,
    notes: str | None = None,
    recorded_at: datetime | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> Observation:
    observation = Observation(
        organization_id=organization_id,
        project_id=project_id,
        field_id=field_id,
        observation_type=observation_type,
        data=data,
        notes=notes,
        recorded_at=recorded_at or utcnow(),
        created_by_type=actor.type.value,
        created_by_id=actor.id,
        source_module=source_module,
        correlation_id=correlation_id,
    )
    session.add(observation)
    session.flush()

    record_mutation(
        session,
        entity_type="observation",
        entity_id=observation.id,
        action="observation.created",
        event_type="openroots.observation.created",
        actor=actor,
        organization_id=organization_id,
        project_id=project_id,
        field_id=field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data={
            "observation_id": observation.id,
            "organization_id": organization_id,
            "project_id": project_id,
            "field_id": field_id,
            "observation_type": observation_type,
            "data": data,
        },
        after={"observation_id": observation.id, "observation_type": observation_type},
    )
    session.commit()
    session.refresh(observation)
    return observation


def create_proposal(
    session: Session,
    *,
    actor: ActorContext,
    organization_id: str,
    project_id: str,
    title: str,
    data: dict[str, Any],
    correlation_id: str,
    observation_id: str | None = None,
    field_id: str | None = None,
    description: str | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> Proposal:
    proposal = Proposal(
        organization_id=organization_id,
        project_id=project_id,
        field_id=field_id,
        observation_id=observation_id,
        title=title,
        description=description,
        data=data,
        status=ProposalStatus.DRAFT.value,
        created_by_type=actor.type.value,
        created_by_id=actor.id,
        source_module=source_module,
        correlation_id=correlation_id,
    )
    session.add(proposal)
    session.flush()

    record_mutation(
        session,
        entity_type="proposal",
        entity_id=proposal.id,
        action="proposal.created",
        event_type="openroots.proposal.created",
        actor=actor,
        organization_id=organization_id,
        project_id=project_id,
        field_id=field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data=_proposal_payload(proposal),
        after=_proposal_payload(proposal),
    )
    session.commit()
    session.refresh(proposal)
    return proposal


def submit_for_review(
    session: Session,
    *,
    proposal_id: str,
    actor: ActorContext,
    correlation_id: str,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> Proposal:
    """Moves a proposal from `draft` (or `changes_requested`) into
    `pending_review` (A4). Not itself in the A7 canonical-event list, but
    invariant 3 requires every mutation to carry an audit record + outbox
    event, so this emits `openroots.proposal.submitted_for_review`."""
    proposal = _get_proposal(session, proposal_id)
    before = _proposal_payload(proposal)
    _transition_proposal(proposal, ProposalStatus.PENDING_REVIEW)
    session.flush()

    record_mutation(
        session,
        entity_type="proposal",
        entity_id=proposal.id,
        action="proposal.submitted_for_review",
        event_type="openroots.proposal.submitted_for_review",
        actor=actor,
        organization_id=proposal.organization_id,
        project_id=proposal.project_id,
        field_id=proposal.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data=_proposal_payload(proposal),
        before=before,
        after=_proposal_payload(proposal),
    )
    session.commit()
    session.refresh(proposal)
    return proposal


def approve_proposal(
    session: Session,
    *,
    proposal_id: str,
    actor: ActorContext,
    correlation_id: str,
    title: str | None = None,
    description: str | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> WorkOrder:
    """The only place a `WorkOrder` is constructed (invariant 2, D4)."""
    _require_reviewer(actor)
    proposal = _get_proposal(session, proposal_id)
    before = _proposal_payload(proposal)
    _transition_proposal(proposal, ProposalStatus.APPROVED)
    proposal.reviewed_by_type = actor.type.value
    proposal.reviewed_by_id = actor.id
    proposal.reviewed_at = utcnow()
    session.flush()

    _, approved_event = record_mutation(
        session,
        entity_type="proposal",
        entity_id=proposal.id,
        action="proposal.approved",
        event_type="openroots.proposal.approved",
        actor=actor,
        organization_id=proposal.organization_id,
        project_id=proposal.project_id,
        field_id=proposal.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data=_proposal_payload(proposal),
        before=before,
        after=_proposal_payload(proposal),
    )
    session.flush()  # populate approved_event.id for the causation link below

    work_order = WorkOrder(
        proposal_id=proposal.id,
        organization_id=proposal.organization_id,
        project_id=proposal.project_id,
        field_id=proposal.field_id,
        title=title or proposal.title,
        description=description or proposal.description,
        status=WorkOrderStatus.REQUESTED.value,
        created_by_type=actor.type.value,
        created_by_id=actor.id,
        source_module=source_module,
        correlation_id=correlation_id,
    )
    session.add(work_order)
    session.flush()

    record_mutation(
        session,
        entity_type="work_order",
        entity_id=work_order.id,
        action="work_order.requested",
        event_type="openroots.work_order.requested",
        actor=actor,
        organization_id=work_order.organization_id,
        project_id=work_order.project_id,
        field_id=work_order.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        causation_id=approved_event.id,
        data={
            "work_order_id": work_order.id,
            "proposal_id": proposal.id,
            "organization_id": work_order.organization_id,
            "project_id": work_order.project_id,
            "field_id": work_order.field_id,
            "title": work_order.title,
            "status": work_order.status,
        },
        after={"status": work_order.status},
    )
    session.commit()
    session.refresh(work_order)
    return work_order


def reject_proposal(
    session: Session,
    *,
    proposal_id: str,
    actor: ActorContext,
    correlation_id: str,
    reason: str | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> Proposal:
    _require_reviewer(actor)
    proposal = _get_proposal(session, proposal_id)
    before = _proposal_payload(proposal)
    _transition_proposal(proposal, ProposalStatus.REJECTED)
    proposal.reviewed_by_type = actor.type.value
    proposal.reviewed_by_id = actor.id
    proposal.reviewed_at = utcnow()
    proposal.review_notes = reason
    session.flush()

    record_mutation(
        session,
        entity_type="proposal",
        entity_id=proposal.id,
        action="proposal.rejected",
        event_type="openroots.proposal.rejected",
        actor=actor,
        organization_id=proposal.organization_id,
        project_id=proposal.project_id,
        field_id=proposal.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data={**_proposal_payload(proposal), "reason": reason},
        before=before,
        after=_proposal_payload(proposal),
    )
    session.commit()
    session.refresh(proposal)
    return proposal


def request_changes(
    session: Session,
    *,
    proposal_id: str,
    actor: ActorContext,
    correlation_id: str,
    notes: str | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> Proposal:
    _require_reviewer(actor)
    proposal = _get_proposal(session, proposal_id)
    before = _proposal_payload(proposal)
    _transition_proposal(proposal, ProposalStatus.CHANGES_REQUESTED)
    proposal.reviewed_by_type = actor.type.value
    proposal.reviewed_by_id = actor.id
    proposal.reviewed_at = utcnow()
    proposal.review_notes = notes
    session.flush()

    record_mutation(
        session,
        entity_type="proposal",
        entity_id=proposal.id,
        action="proposal.changes_requested",
        event_type="openroots.proposal.changes_requested",
        actor=actor,
        organization_id=proposal.organization_id,
        project_id=proposal.project_id,
        field_id=proposal.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data={**_proposal_payload(proposal), "notes": notes},
        before=before,
        after=_proposal_payload(proposal),
    )
    session.commit()
    session.refresh(proposal)
    return proposal


def record_evidence(
    session: Session,
    *,
    work_order_id: str,
    actor: ActorContext,
    evidence_type: str,
    data: dict[str, Any],
    correlation_id: str,
    notes: str | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> EvidenceItem:
    work_order = _get_work_order(session, work_order_id)

    evidence = EvidenceItem(
        work_order_id=work_order.id,
        evidence_type=evidence_type,
        data=data,
        notes=notes,
        created_by_type=actor.type.value,
        created_by_id=actor.id,
        source_module=source_module,
        correlation_id=correlation_id,
    )
    session.add(evidence)
    session.flush()

    record_mutation(
        session,
        entity_type="evidence_item",
        entity_id=evidence.id,
        action="evidence.recorded",
        event_type="openroots.evidence.recorded",
        actor=actor,
        organization_id=work_order.organization_id,
        project_id=work_order.project_id,
        field_id=work_order.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data={
            "evidence_item_id": evidence.id,
            "work_order_id": work_order.id,
            "evidence_type": evidence_type,
            "data": data,
        },
        after={"evidence_type": evidence_type},
    )
    session.commit()
    session.refresh(evidence)
    return evidence


def complete_work_order(
    session: Session,
    *,
    work_order_id: str,
    actor: ActorContext,
    correlation_id: str,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> WorkOrder:
    work_order = _get_work_order(session, work_order_id)
    _transition_work_order(work_order, WorkOrderStatus.COMPLETED)
    work_order.completed_at = utcnow()
    session.flush()

    record_mutation(
        session,
        entity_type="work_order",
        entity_id=work_order.id,
        action="work_order.completed",
        event_type="openroots.work_order.completed",
        actor=actor,
        organization_id=work_order.organization_id,
        project_id=work_order.project_id,
        field_id=work_order.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data={
            "work_order_id": work_order.id,
            "proposal_id": work_order.proposal_id,
            "status": work_order.status,
        },
        after={"status": work_order.status},
    )
    session.commit()
    session.refresh(work_order)
    return work_order


def record_learning(
    session: Session,
    *,
    work_order_id: str,
    actor: ActorContext,
    summary: str,
    data: dict[str, Any],
    correlation_id: str,
    outcome: str | None = None,
    source_module: str = DEFAULT_SOURCE_MODULE,
) -> LearningRecord:
    work_order = _get_work_order(session, work_order_id)

    learning = LearningRecord(
        work_order_id=work_order.id,
        summary=summary,
        data=data,
        outcome=outcome,
        created_by_type=actor.type.value,
        created_by_id=actor.id,
        source_module=source_module,
        correlation_id=correlation_id,
    )
    session.add(learning)
    session.flush()

    record_mutation(
        session,
        entity_type="learning_record",
        entity_id=learning.id,
        action="learning.recorded",
        event_type="openroots.learning.recorded",
        actor=actor,
        organization_id=work_order.organization_id,
        project_id=work_order.project_id,
        field_id=work_order.field_id,
        correlation_id=correlation_id,
        source_module=source_module,
        data={
            "learning_record_id": learning.id,
            "work_order_id": work_order.id,
            "summary": summary,
            "outcome": outcome,
            "data": data,
        },
        after={"outcome": outcome},
    )
    session.commit()
    session.refresh(learning)
    return learning


__all__ = [
    "approve_proposal",
    "complete_work_order",
    "create_observation",
    "create_proposal",
    "record_evidence",
    "record_learning",
    "reject_proposal",
    "request_changes",
    "submit_for_review",
]

"""The Observe -> Propose -> Review -> Act -> Learn workflow domain (A3-A5).

State machines (A4, A5) are enforced in the service layer
(`openroots_api.services.workflow`); these models only declare the states as
plain strings plus the enums callers should use.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from openroots_api.models.base import Base, JSONType, TraceabilityMixin, UUIDPrimaryKeyMixin, utcnow


class ProposalStatus(StrEnum):
    """draft -> pending_review -> approved | rejected | changes_requested;
    changes_requested -> pending_review; approved/rejected are terminal (A4)."""

    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"


#: Allowed `from -> {to, ...}` transitions for the proposal state machine (A4).
PROPOSAL_TRANSITIONS: dict[ProposalStatus, frozenset[ProposalStatus]] = {
    ProposalStatus.DRAFT: frozenset({ProposalStatus.PENDING_REVIEW}),
    ProposalStatus.PENDING_REVIEW: frozenset(
        {ProposalStatus.APPROVED, ProposalStatus.REJECTED, ProposalStatus.CHANGES_REQUESTED}
    ),
    ProposalStatus.CHANGES_REQUESTED: frozenset({ProposalStatus.PENDING_REVIEW}),
    ProposalStatus.APPROVED: frozenset(),
    ProposalStatus.REJECTED: frozenset(),
}


class WorkOrderStatus(StrEnum):
    """requested -> dispatched -> in_progress -> completed | cancelled (A5,
    platform view only; modules own their own fine-grained execution states)."""

    REQUESTED = "requested"
    DISPATCHED = "dispatched"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


#: Allowed `from -> {to, ...}` transitions for the work-order state machine (A5).
#: `requested` may jump straight to `completed`/`cancelled` because Slice A does
#: not expose service functions to record `dispatched`/`in_progress` (module
#: fine-grained execution states, per A5); those intermediate states are still
#: valid resting states, they are just not mandatory stops.
WORK_ORDER_TRANSITIONS: dict[WorkOrderStatus, frozenset[WorkOrderStatus]] = {
    WorkOrderStatus.REQUESTED: frozenset(
        {
            WorkOrderStatus.DISPATCHED,
            WorkOrderStatus.IN_PROGRESS,
            WorkOrderStatus.COMPLETED,
            WorkOrderStatus.CANCELLED,
        }
    ),
    WorkOrderStatus.DISPATCHED: frozenset(
        {WorkOrderStatus.IN_PROGRESS, WorkOrderStatus.COMPLETED, WorkOrderStatus.CANCELLED}
    ),
    WorkOrderStatus.IN_PROGRESS: frozenset({WorkOrderStatus.COMPLETED, WorkOrderStatus.CANCELLED}),
    WorkOrderStatus.COMPLETED: frozenset(),
    WorkOrderStatus.CANCELLED: frozenset(),
}


class Observation(Base, UUIDPrimaryKeyMixin, TraceabilityMixin):
    __tablename__ = "observations"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    field_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("fields.id"), nullable=True)
    observation_type: Mapped[str] = mapped_column(String(100))
    data: Mapped[dict[str, Any]] = mapped_column(JSONType)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    notes: Mapped[str | None] = mapped_column(String(2000), nullable=True)


class Proposal(Base, UUIDPrimaryKeyMixin, TraceabilityMixin):
    __tablename__ = "proposals"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    field_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("fields.id"), nullable=True)
    observation_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("observations.id"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(4000), nullable=True)
    data: Mapped[dict[str, Any]] = mapped_column(JSONType)
    status: Mapped[str] = mapped_column(String(32), default=ProposalStatus.DRAFT.value)

    reviewed_by_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reviewed_by_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(String(4000), nullable=True)


class WorkOrder(Base, UUIDPrimaryKeyMixin, TraceabilityMixin):
    """Only ever constructed inside `services.workflow.approve_proposal` (D4)."""

    __tablename__ = "work_orders"

    proposal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("proposals.id"), unique=True, index=True
    )
    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    field_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("fields.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(4000), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default=WorkOrderStatus.REQUESTED.value)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EvidenceItem(Base, UUIDPrimaryKeyMixin, TraceabilityMixin):
    __tablename__ = "evidence_items"

    work_order_id: Mapped[str] = mapped_column(String(36), ForeignKey("work_orders.id"), index=True)
    evidence_type: Mapped[str] = mapped_column(String(100))
    data: Mapped[dict[str, Any]] = mapped_column(JSONType)
    notes: Mapped[str | None] = mapped_column(String(2000), nullable=True)


class LearningRecord(Base, UUIDPrimaryKeyMixin, TraceabilityMixin):
    __tablename__ = "learning_records"

    work_order_id: Mapped[str] = mapped_column(String(36), ForeignKey("work_orders.id"), index=True)
    summary: Mapped[str] = mapped_column(String(2000))
    data: Mapped[dict[str, Any]] = mapped_column(JSONType)
    outcome: Mapped[str | None] = mapped_column(String(200), nullable=True)


class AuditRecord(Base, UUIDPrimaryKeyMixin):
    """One row per domain mutation, written in the same transaction (D6)."""

    __tablename__ = "audit_records"

    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(36), index=True)
    action: Mapped[str] = mapped_column(String(100))
    actor_type: Mapped[str] = mapped_column(String(32))
    actor_id: Mapped[str] = mapped_column(String(36))
    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id"), index=True
    )
    source_module: Mapped[str] = mapped_column(String(64))
    correlation_id: Mapped[str] = mapped_column(String(36), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    context: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)

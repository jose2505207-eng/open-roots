"""Explicit dict serializers for the Slice B HTTP responses.

Kept separate from the ORM models on purpose: what an API client sees is a
deliberate wire contract, not "whatever columns the table happens to have".
"""

from __future__ import annotations

from typing import Any

from openroots_api.models.events import iso8601_z
from openroots_api.models.workflow import (
    EvidenceItem,
    LearningRecord,
    Observation,
    Proposal,
    WorkOrder,
)


def serialize_observation(observation: Observation) -> dict[str, Any]:
    return {
        "id": observation.id,
        "organization_id": observation.organization_id,
        "project_id": observation.project_id,
        "field_id": observation.field_id,
        "observation_type": observation.observation_type,
        "data": observation.data,
        "notes": observation.notes,
        "recorded_at": iso8601_z(observation.recorded_at),
        "created_at": iso8601_z(observation.created_at),
        "created_by_type": observation.created_by_type,
        "created_by_id": observation.created_by_id,
        "source_module": observation.source_module,
        "correlation_id": observation.correlation_id,
    }


def serialize_proposal(proposal: Proposal) -> dict[str, Any]:
    return {
        "id": proposal.id,
        "organization_id": proposal.organization_id,
        "project_id": proposal.project_id,
        "field_id": proposal.field_id,
        "observation_id": proposal.observation_id,
        "title": proposal.title,
        "description": proposal.description,
        "data": proposal.data,
        "status": proposal.status,
        "reviewed_by_type": proposal.reviewed_by_type,
        "reviewed_by_id": proposal.reviewed_by_id,
        "reviewed_at": iso8601_z(proposal.reviewed_at) if proposal.reviewed_at else None,
        "review_notes": proposal.review_notes,
        "created_at": iso8601_z(proposal.created_at),
        "created_by_type": proposal.created_by_type,
        "created_by_id": proposal.created_by_id,
        "source_module": proposal.source_module,
        "correlation_id": proposal.correlation_id,
    }


def serialize_work_order(work_order: WorkOrder) -> dict[str, Any]:
    return {
        "id": work_order.id,
        "proposal_id": work_order.proposal_id,
        "organization_id": work_order.organization_id,
        "project_id": work_order.project_id,
        "field_id": work_order.field_id,
        "title": work_order.title,
        "description": work_order.description,
        "status": work_order.status,
        "completed_at": iso8601_z(work_order.completed_at) if work_order.completed_at else None,
        "created_at": iso8601_z(work_order.created_at),
        "created_by_type": work_order.created_by_type,
        "created_by_id": work_order.created_by_id,
        "source_module": work_order.source_module,
        "correlation_id": work_order.correlation_id,
    }


def serialize_evidence(evidence: EvidenceItem) -> dict[str, Any]:
    return {
        "id": evidence.id,
        "work_order_id": evidence.work_order_id,
        "evidence_type": evidence.evidence_type,
        "data": evidence.data,
        "notes": evidence.notes,
        "created_at": iso8601_z(evidence.created_at),
        "created_by_type": evidence.created_by_type,
        "created_by_id": evidence.created_by_id,
        "source_module": evidence.source_module,
        "correlation_id": evidence.correlation_id,
    }


def serialize_learning(learning: LearningRecord) -> dict[str, Any]:
    return {
        "id": learning.id,
        "work_order_id": learning.work_order_id,
        "summary": learning.summary,
        "data": learning.data,
        "outcome": learning.outcome,
        "created_at": iso8601_z(learning.created_at),
        "created_by_type": learning.created_by_type,
        "created_by_id": learning.created_by_id,
        "source_module": learning.source_module,
        "correlation_id": learning.correlation_id,
    }


__all__ = [
    "serialize_evidence",
    "serialize_learning",
    "serialize_observation",
    "serialize_proposal",
    "serialize_work_order",
]

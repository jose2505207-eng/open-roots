"""Pydantic request bodies for the Slice B HTTP surface, plus the module-event
envelope (D3) that inbound webhooks (B3) are validated against.

Response bodies are plain `dict[str, Any]` built by `api.serializers` — the
domain models already have a canonical wire shape (`EventOutbox.to_envelope`)
and we follow the same "explicit dict" convention here rather than mirroring
every ORM model in a second Pydantic layer.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ObservationCreate(BaseModel):
    project_id: str
    observation_type: str
    data: dict[str, Any] = Field(default_factory=dict)
    field_id: str | None = None
    notes: str | None = None
    correlation_id: str | None = None


class ProposalCreate(BaseModel):
    project_id: str
    title: str
    data: dict[str, Any] = Field(default_factory=dict)
    field_id: str | None = None
    observation_id: str | None = None
    description: str | None = None
    correlation_id: str | None = None


class ProposalSubmit(BaseModel):
    correlation_id: str | None = None


class ProposalApprove(BaseModel):
    title: str | None = None
    description: str | None = None
    correlation_id: str | None = None


class ProposalReject(BaseModel):
    reason: str | None = None
    correlation_id: str | None = None


class ProposalRequestChanges(BaseModel):
    notes: str | None = None
    correlation_id: str | None = None


class WorkOrderComplete(BaseModel):
    correlation_id: str | None = None


class EvidenceCreate(BaseModel):
    evidence_type: str
    data: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None
    correlation_id: str | None = None


class LearningCreate(BaseModel):
    summary: str
    data: dict[str, Any] = Field(default_factory=dict)
    outcome: str | None = None
    correlation_id: str | None = None


class ModuleEventActor(BaseModel):
    type: str
    id: str


class ModuleEventEnvelope(BaseModel):
    """The inbound module-event envelope (D3): the same shape platform events
    are published in, sent back to us by modules over the webhook."""

    event_id: str
    event_type: str
    event_version: str
    occurred_at: str
    source: str
    source_version: str
    installation_id: str | None = None
    organization_id: str
    project_id: str | None = None
    field_id: str | None = None
    actor: ModuleEventActor
    correlation_id: str
    causation_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "EvidenceCreate",
    "LearningCreate",
    "ModuleEventEnvelope",
    "ObservationCreate",
    "ProposalApprove",
    "ProposalCreate",
    "ProposalReject",
    "ProposalRequestChanges",
    "ProposalSubmit",
    "WorkOrderComplete",
]

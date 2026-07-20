"""Open Roots core ORM models (A3).

Importing this package registers every table on `Base.metadata`, which is what
`Base.metadata.create_all()` (tests) and the Alembic environment (migrations)
rely on.
"""

from __future__ import annotations

from openroots_api.models.base import Base, JSONType
from openroots_api.models.events import EventOutbox, ModuleEventInbox
from openroots_api.models.geo import Farm, Field, Project
from openroots_api.models.identity import ApiKey, Membership, Organization, User
from openroots_api.models.workflow import (
    PROPOSAL_TRANSITIONS,
    WORK_ORDER_TRANSITIONS,
    AuditRecord,
    EvidenceItem,
    LearningRecord,
    Observation,
    Proposal,
    ProposalStatus,
    WorkOrder,
    WorkOrderStatus,
)

__all__ = [
    "PROPOSAL_TRANSITIONS",
    "WORK_ORDER_TRANSITIONS",
    "ApiKey",
    "AuditRecord",
    "Base",
    "EventOutbox",
    "EvidenceItem",
    "Farm",
    "Field",
    "JSONType",
    "LearningRecord",
    "Membership",
    "ModuleEventInbox",
    "Observation",
    "Organization",
    "Project",
    "Proposal",
    "ProposalStatus",
    "User",
    "WorkOrder",
    "WorkOrderStatus",
]

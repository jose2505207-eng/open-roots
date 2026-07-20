"""Actor identity shared by the ORM layer, the service layer, and (Slice B) HTTP auth.

`ActorType` and `MembershipRole` are plain `StrEnum`s so they serialize cleanly
into JSON columns (event envelopes, audit records) without extra encoding.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ActorType(StrEnum):
    """Who/what caused a mutation. Matches the event envelope's `actor.type`."""

    USER = "user"
    SERVICE = "service"
    MODULE = "module"


class MembershipRole(StrEnum):
    ADMIN = "admin"
    REVIEWER = "reviewer"
    MEMBER = "member"


#: Roles allowed to approve/reject/request-changes on a proposal (decision D4).
REVIEW_ROLES = frozenset({MembershipRole.ADMIN, MembershipRole.REVIEWER})


@dataclass(frozen=True, slots=True)
class ActorContext:
    """The acting identity for a service-layer call.

    `role` is only meaningful for `ActorType.USER` actors (it is the actor's
    membership role in the organization the mutation targets); services and
    modules never carry a review role.
    """

    type: ActorType
    id: str
    role: MembershipRole | None = None

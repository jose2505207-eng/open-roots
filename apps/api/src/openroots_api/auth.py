"""Bearer API-key authentication (Slice B, B1).

Resolves an `Authorization: Bearer <token>` header into a `RequestActor`: the
`ActorContext` the service layer expects (Slice A's shape, untouched) plus the
organization the key belongs to, which every Slice B endpoint uses to scope its
queries. There is no key-issuance endpoint in this slice; tests create
`ApiKey` rows directly (see `apps/api/tests/conftest.py`).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.actor import ActorContext, ActorType, MembershipRole
from openroots_api.db import get_session
from openroots_api.models.identity import ApiKey, Membership


def hash_api_key(token: str) -> str:
    """Deterministic, non-reversible digest stored in `api_keys.key_hash`."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class RequestActor:
    """The resolved identity of an authenticated HTTP request.

    `actor` is passed straight through to the service layer; `organization_id`
    is the org every Slice B endpoint scopes its queries to (the org is
    inferred from the key, never taken from the request body/path).
    """

    actor: ActorContext
    organization_id: str
    api_key_id: str


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(status_code=401, detail=message)


def get_current_actor(
    authorization: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> RequestActor:
    if authorization is None or not authorization.startswith("Bearer "):
        raise _unauthorized("missing or malformed Authorization header")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise _unauthorized("missing bearer token")

    key_hash = hash_api_key(token)
    api_key = session.scalars(select(ApiKey).where(ApiKey.key_hash == key_hash)).one_or_none()
    if api_key is None or api_key.revoked_at is not None:
        raise _unauthorized("invalid or revoked API key")

    actor_type = ActorType(api_key.actor_type)
    role: MembershipRole | None = None
    actor_id = api_key.id

    if actor_type is ActorType.USER:
        if api_key.user_id is None:
            raise _unauthorized("user API key is missing a user")
        membership = session.scalars(
            select(Membership).where(
                Membership.organization_id == api_key.organization_id,
                Membership.user_id == api_key.user_id,
            )
        ).one_or_none()
        if membership is None:
            raise _unauthorized("user is not a member of the key's organization")
        role = MembershipRole(membership.role)
        actor_id = api_key.user_id

    return RequestActor(
        actor=ActorContext(type=actor_type, id=actor_id, role=role),
        organization_id=api_key.organization_id,
        api_key_id=api_key.id,
    )


__all__ = ["RequestActor", "get_current_actor", "hash_api_key"]

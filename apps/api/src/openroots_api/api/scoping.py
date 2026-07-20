"""Org-scoping helpers shared by every Slice B router.

B1 requires every query to be organization-scoped, and cross-org access must
come back as 404 (never 403) so existence doesn't leak (see the service-layer
error map in `api.errors`). Routers fetch the target row *here*, filtered by
organization, before ever calling into the service layer — the service layer
itself only knows entity ids (Slice A invariant, left untouched).
"""

from __future__ import annotations

from typing import Protocol

from fastapi import HTTPException
from sqlalchemy.orm import Session


class _HasOrganizationId(Protocol):
    organization_id: str


def get_or_404[ModelT: _HasOrganizationId](
    session: Session, model: type[ModelT], entity_id: str, *, organization_id: str
) -> ModelT:
    entity = session.get(model, entity_id)
    if entity is None or entity.organization_id != organization_id:
        raise HTTPException(status_code=404, detail=f"{model.__name__} {entity_id!r} not found")
    return entity


__all__ = ["get_or_404"]

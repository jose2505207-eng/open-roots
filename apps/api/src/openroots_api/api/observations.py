"""Observation endpoints (B2): create, get, list. Every query org-scoped (B1)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from openroots_api.api.schemas import ObservationCreate
from openroots_api.api.scoping import get_or_404
from openroots_api.api.serializers import serialize_observation
from openroots_api.auth import RequestActor, get_current_actor
from openroots_api.db import get_session
from openroots_api.models.workflow import Observation
from openroots_api.services import workflow

router = APIRouter(prefix="/observations", tags=["observations"])


@router.post("", status_code=201)
def create_observation(
    body: ObservationCreate,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    observation = workflow.create_observation(
        session,
        actor=request_actor.actor,
        organization_id=request_actor.organization_id,
        project_id=body.project_id,
        field_id=body.field_id,
        observation_type=body.observation_type,
        data=body.data,
        notes=body.notes,
        correlation_id=body.correlation_id or str(uuid.uuid4()),
    )
    return serialize_observation(observation)


@router.get("/{observation_id}")
def get_observation(
    observation_id: str,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    observation = get_or_404(
        session, Observation, observation_id, organization_id=request_actor.organization_id
    )
    return serialize_observation(observation)


@router.get("")
def list_observations(
    project_id: str | None = None,
    field_id: str | None = None,
    request_actor: RequestActor = Depends(get_current_actor),
    session: Session = Depends(get_session),
) -> list[dict[str, Any]]:
    stmt = select(Observation).where(Observation.organization_id == request_actor.organization_id)
    if project_id is not None:
        stmt = stmt.where(Observation.project_id == project_id)
    if field_id is not None:
        stmt = stmt.where(Observation.field_id == field_id)
    stmt = stmt.order_by(Observation.recorded_at.desc())
    observations = session.scalars(stmt).all()
    return [serialize_observation(o) for o in observations]


__all__ = ["router"]

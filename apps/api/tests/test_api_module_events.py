"""B3: module webhook ingestion — signature verification (both styles),
idempotency via `module_event_inbox`, and the keyline/agave event mappings."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from typing import Any

from fastapi.testclient import TestClient
from openroots_api.models import Field, ModuleEventInbox, Organization, Project, Proposal
from sqlalchemy import select
from sqlalchemy.orm import Session

KEYLINE_SECRET = "test-keyline-secret"
AGAVE_SECRET = "test-agave-secret"


def _agave_headers(raw_body: bytes) -> dict[str, str]:
    signature = hmac.new(AGAVE_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return {"X-Agave-Signature": signature}


def _keyline_headers(raw_body: bytes, *, timestamp: int | None = None) -> dict[str, str]:
    ts = timestamp if timestamp is not None else int(time.time())
    signed_payload = f"{ts}.".encode() + raw_body
    signature = hmac.new(KEYLINE_SECRET.encode(), signed_payload, hashlib.sha256).hexdigest()
    return {"X-Keyline-Signature": f"t={ts},v1={signature}"}


def _keyline_envelope(
    *,
    organization_id: str,
    project_id: str | None,
    field_id: str | None,
    event_type: str = "keyline.recommendation.submitted",
    event_id: str | None = None,
) -> dict[str, Any]:
    return {
        "event_id": event_id or str(uuid.uuid4()),
        "event_type": event_type,
        "event_version": "1.0",
        "occurred_at": "2026-07-20T00:00:00Z",
        "source": "keyline-studio",
        "source_version": "1.0.0",
        "installation_id": None,
        "organization_id": organization_id,
        "project_id": project_id,
        "field_id": field_id,
        "actor": {"type": "module", "id": "keyline-studio"},
        "correlation_id": str(uuid.uuid4()),
        "causation_id": None,
        "data": {"title": "Apply nitrogen", "recommendation": "apply_nitrogen"},
    }


def _agave_envelope(
    *,
    organization_id: str,
    external_workflow_id: str | None,
    event_id: str | None = None,
) -> dict[str, Any]:
    return {
        "event_id": event_id or str(uuid.uuid4()),
        "event_type": "agave.work_order.completed",
        "event_version": "1.0",
        "occurred_at": "2026-07-20T00:00:00Z",
        "source": "agave-field",
        "source_version": "1.0.0",
        "installation_id": None,
        "organization_id": organization_id,
        "project_id": None,
        "field_id": None,
        "actor": {"type": "module", "id": "agave-field"},
        "correlation_id": str(uuid.uuid4()),
        "causation_id": None,
        "data": {"external_workflow_id": external_workflow_id},
    }


def test_keyline_recommendation_creates_proposal_pending_review(
    client: TestClient,
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
) -> None:
    envelope = _keyline_envelope(
        organization_id=organization.id, project_id=project.id, field_id=field.id
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events", content=raw_body, headers=_keyline_headers(raw_body)
    )
    assert response.status_code == 202, response.text
    assert response.json() == {"status": "processed", "event_id": envelope["event_id"]}

    proposal = db_session.scalars(
        select(Proposal).where(Proposal.correlation_id == envelope["correlation_id"])
    ).one()
    assert proposal.status == "pending_review"
    assert proposal.source_module == "keyline-studio"
    assert proposal.organization_id == organization.id

    inbox = db_session.scalars(
        select(ModuleEventInbox).where(ModuleEventInbox.event_id == envelope["event_id"])
    ).one()
    assert inbox.status == "processed"


def test_analysis_completed_also_creates_proposal(
    client: TestClient, db_session: Session, organization: Organization, project: Project
) -> None:
    envelope = _keyline_envelope(
        organization_id=organization.id,
        project_id=project.id,
        field_id=None,
        event_type="keyline.analysis.completed",
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events", content=raw_body, headers=_keyline_headers(raw_body)
    )
    assert response.status_code == 202
    assert response.json()["status"] == "processed"


def test_duplicate_event_id_is_deduped_without_reprocessing(
    client: TestClient, db_session: Session, organization: Organization, project: Project
) -> None:
    event_id = str(uuid.uuid4())
    envelope = _keyline_envelope(
        organization_id=organization.id, project_id=project.id, field_id=None, event_id=event_id
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    headers = _keyline_headers(raw_body)

    first = client.post("/api/v1/module-events", content=raw_body, headers=headers)
    assert first.status_code == 202
    assert first.json()["status"] == "processed"

    second = client.post("/api/v1/module-events", content=raw_body, headers=headers)
    assert second.status_code == 202
    assert second.json() == {"status": "duplicate", "event_id": event_id}

    proposals = db_session.scalars(
        select(Proposal).where(Proposal.correlation_id == envelope["correlation_id"])
    ).all()
    assert len(proposals) == 1


def test_unknown_organization_marks_inbox_row_unmatched(
    client: TestClient, db_session: Session
) -> None:
    envelope = _keyline_envelope(
        organization_id=str(uuid.uuid4()), project_id=str(uuid.uuid4()), field_id=None
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events", content=raw_body, headers=_keyline_headers(raw_body)
    )
    assert response.status_code == 202
    assert response.json()["status"] == "unmatched"

    inbox = db_session.scalars(
        select(ModuleEventInbox).where(ModuleEventInbox.event_id == envelope["event_id"])
    ).one()
    assert inbox.status == "unmatched"


def test_agave_work_order_completed_completes_matching_work_order(
    client: TestClient,
    db_session: Session,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_actor: Any,
) -> None:
    from openroots_api.services import workflow

    proposal = workflow.create_proposal(
        db_session,
        actor=reviewer_actor,
        organization_id=organization.id,
        project_id=project.id,
        field_id=field.id,
        title="Apply cover crop",
        data={},
        correlation_id=str(uuid.uuid4()),
    )
    workflow.submit_for_review(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    work_order = workflow.approve_proposal(
        db_session, proposal_id=proposal.id, actor=reviewer_actor, correlation_id=str(uuid.uuid4())
    )
    assert work_order.status == "requested"

    envelope = _agave_envelope(organization_id=organization.id, external_workflow_id=work_order.id)
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events", content=raw_body, headers=_agave_headers(raw_body)
    )
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "processed"

    db_session.refresh(work_order)
    assert work_order.status == "completed"


def test_agave_work_order_completed_unmatched_when_id_unknown(
    client: TestClient, db_session: Session, organization: Organization
) -> None:
    envelope = _agave_envelope(
        organization_id=organization.id, external_workflow_id=str(uuid.uuid4())
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events", content=raw_body, headers=_agave_headers(raw_body)
    )
    assert response.status_code == 202
    assert response.json()["status"] == "unmatched"


def test_unmapped_event_type_is_accepted_and_stored(
    client: TestClient, db_session: Session, organization: Organization
) -> None:
    envelope = _keyline_envelope(
        organization_id=organization.id,
        project_id=None,
        field_id=None,
        event_type="keyline.something.else",
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events", content=raw_body, headers=_keyline_headers(raw_body)
    )
    assert response.status_code == 202
    assert response.json()["status"] == "stored"


def test_bad_signature_is_rejected(client: TestClient, organization: Organization) -> None:
    envelope = _keyline_envelope(organization_id=organization.id, project_id=None, field_id=None)
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers={"X-Keyline-Signature": "t=1,v1=deadbeef"},
    )
    assert response.status_code == 401


def test_missing_signature_is_rejected(client: TestClient, organization: Organization) -> None:
    envelope = _keyline_envelope(organization_id=organization.id, project_id=None, field_id=None)
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post("/api/v1/module-events", content=raw_body)
    assert response.status_code == 401


def test_stale_keyline_timestamp_is_rejected(
    client: TestClient, organization: Organization
) -> None:
    envelope = _keyline_envelope(organization_id=organization.id, project_id=None, field_id=None)
    raw_body = json.dumps(envelope).encode("utf-8")
    stale_timestamp = int(time.time()) - 3600
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers=_keyline_headers(raw_body, timestamp=stale_timestamp),
    )
    assert response.status_code == 401

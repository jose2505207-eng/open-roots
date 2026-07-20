"""B4: a service-actor API key can never approve a proposal (D4/A6, unweakened
in Slice B) and the module-event webhook rejects bad/stale/impersonated
signatures while deduping repeats without re-running their side effects."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from typing import Any

from fastapi.testclient import TestClient
from openroots_api.models import Organization, Project, Proposal
from sqlalchemy import select
from sqlalchemy.orm import Session

# Must match `tests/security/conftest.py`'s `app_settings` fixture, which is
# what actually configures the running app's accepted webhook secrets.
KEYLINE_SECRET = "security-test-keyline-secret"
AGAVE_SECRET = "security-test-agave-secret"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_service_actor_key_gets_403_on_approve(
    client: TestClient,
    org_a_reviewer_token: str,
    org_a_service_token: str,
    project_a: Project,
) -> None:
    created = client.post(
        "/api/v1/proposals",
        headers=_auth(org_a_reviewer_token),
        json={"project_id": project_a.id, "title": "Needs review", "data": {}},
    ).json()
    client.post(
        f"/api/v1/proposals/{created['id']}/submit", headers=_auth(org_a_reviewer_token), json={}
    )

    response = client.post(
        f"/api/v1/proposals/{created['id']}/approve",
        headers=_auth(org_a_service_token),
        json={},
    )
    assert response.status_code == 403


def _keyline_envelope(
    *, organization_id: str, project_id: str, event_id: str | None = None
) -> dict[str, Any]:
    return {
        "event_id": event_id or str(uuid.uuid4()),
        "event_type": "keyline.recommendation.submitted",
        "event_version": "1.0",
        "occurred_at": "2026-07-20T00:00:00Z",
        "source": "keyline-studio",
        "source_version": "1.0.0",
        "installation_id": None,
        "organization_id": organization_id,
        "project_id": project_id,
        "field_id": None,
        "actor": {"type": "module", "id": "keyline-studio"},
        "correlation_id": str(uuid.uuid4()),
        "causation_id": None,
        "data": {"title": "Apply nitrogen"},
    }


def _keyline_headers(
    raw_body: bytes, *, secret: str, timestamp: int | None = None
) -> dict[str, str]:
    ts = timestamp if timestamp is not None else int(time.time())
    signed_payload = f"{ts}.".encode() + raw_body
    signature = hmac.new(secret.encode(), signed_payload, hashlib.sha256).hexdigest()
    return {"X-Keyline-Signature": f"t={ts},v1={signature}"}


def test_webhook_bad_signature_returns_401(
    client: TestClient, org_a: Organization, project_a: Project
) -> None:
    envelope = _keyline_envelope(organization_id=org_a.id, project_id=project_a.id)
    raw_body = json.dumps(envelope).encode("utf-8")
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers=_keyline_headers(raw_body, secret="wrong-secret"),
    )
    assert response.status_code == 401


def test_webhook_stale_timestamp_returns_401(
    client: TestClient, org_a: Organization, project_a: Project
) -> None:
    envelope = _keyline_envelope(organization_id=org_a.id, project_id=project_a.id)
    raw_body = json.dumps(envelope).encode("utf-8")
    stale_timestamp = int(time.time()) - 3600
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers=_keyline_headers(raw_body, secret=KEYLINE_SECRET, timestamp=stale_timestamp),
    )
    assert response.status_code == 401


def test_webhook_duplicate_event_id_is_deduped_with_exactly_one_side_effect(
    client: TestClient, db_session: Session, org_a: Organization, project_a: Project
) -> None:
    event_id = str(uuid.uuid4())
    envelope = _keyline_envelope(
        organization_id=org_a.id, project_id=project_a.id, event_id=event_id
    )
    raw_body = json.dumps(envelope).encode("utf-8")
    headers = _keyline_headers(raw_body, secret=KEYLINE_SECRET)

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


def test_agave_webhook_wrong_secret_returns_401(client: TestClient, org_a: Organization) -> None:
    envelope = {
        "event_id": str(uuid.uuid4()),
        "event_type": "agave.work_order.completed",
        "event_version": "1.0",
        "occurred_at": "2026-07-20T00:00:00Z",
        "source": "agave-field",
        "source_version": "1.0.0",
        "installation_id": None,
        "organization_id": org_a.id,
        "project_id": None,
        "field_id": None,
        "actor": {"type": "module", "id": "agave-field"},
        "correlation_id": str(uuid.uuid4()),
        "causation_id": None,
        "data": {"external_workflow_id": "does-not-exist"},
    }
    raw_body = json.dumps(envelope).encode("utf-8")
    wrong_signature = hmac.new(b"wrong-secret", raw_body, hashlib.sha256).hexdigest()
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers={"X-Agave-Signature": wrong_signature},
    )
    assert response.status_code == 401
    assert AGAVE_SECRET  # sanity: the real secret exists but was not used above


def test_module_impersonation_with_another_modules_valid_secret_is_rejected(
    client: TestClient, org_a: Organization, project_a: Project
) -> None:
    """An attacker who knows agave-field's secret must not be able to forge a
    keyline-studio event merely by setting `source: "keyline-studio"` in the
    envelope: the signature is checked against the secret configured for the
    *claimed* source, so a signature that is genuinely valid — just for a
    different module — is still rejected."""
    envelope = _keyline_envelope(organization_id=org_a.id, project_id=project_a.id)
    assert envelope["source"] == "keyline-studio"
    raw_body = json.dumps(envelope).encode("utf-8")
    # Correctly computed HMAC, but with agave-field's secret rather than
    # keyline-studio's — a valid signature for the wrong module.
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers=_keyline_headers(raw_body, secret=AGAVE_SECRET),
    )
    assert response.status_code == 401


def test_module_impersonation_via_agave_style_header_is_rejected(
    client: TestClient, org_a: Organization
) -> None:
    """Same attack, other signature style: a valid Agave-style signature made
    with keyline-studio's secret must not authenticate an envelope claiming
    `source: "agave-field"`."""
    envelope = {
        "event_id": str(uuid.uuid4()),
        "event_type": "agave.work_order.completed",
        "event_version": "1.0",
        "occurred_at": "2026-07-20T00:00:00Z",
        "source": "agave-field",
        "source_version": "1.0.0",
        "installation_id": None,
        "organization_id": org_a.id,
        "project_id": None,
        "field_id": None,
        "actor": {"type": "module", "id": "agave-field"},
        "correlation_id": str(uuid.uuid4()),
        "causation_id": None,
        "data": {"external_workflow_id": "does-not-exist"},
    }
    raw_body = json.dumps(envelope).encode("utf-8")
    wrong_module_signature = hmac.new(KEYLINE_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers={"X-Agave-Signature": wrong_module_signature},
    )
    assert response.status_code == 401


def test_unknown_module_source_is_rejected(client: TestClient, org_a: Organization) -> None:
    envelope = _keyline_envelope(organization_id=org_a.id, project_id=str(uuid.uuid4()))
    envelope["source"] = "some-unregistered-module"
    raw_body = json.dumps(envelope).encode("utf-8")
    # No secret is configured for this source at all, so the request must be
    # rejected before any HMAC comparison is even attempted.
    response = client.post(
        "/api/v1/module-events",
        content=raw_body,
        headers=_keyline_headers(raw_body, secret="whatever"),
    )
    assert response.status_code == 401

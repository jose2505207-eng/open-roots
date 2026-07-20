"""B2: the /api/v1 HTTP surface over the Slice A service layer — the same
observation -> proposal -> approve -> work order -> evidence -> learning
lineage as `test_lineage.py`, driven through the API instead of the service
layer directly, plus the field timeline and events endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient
from openroots_api.models import Field, Organization, Project


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_full_lineage_via_http(
    client: TestClient,
    organization: Organization,
    project: Project,
    field: Field,
    reviewer_api_key: str,
    admin_api_key: str,
) -> None:
    headers = _auth(reviewer_api_key)

    obs_response = client.post(
        "/api/v1/observations",
        headers=headers,
        json={
            "project_id": project.id,
            "field_id": field.id,
            "observation_type": "soil_moisture",
            "data": {"value": 12},
        },
    )
    assert obs_response.status_code == 201, obs_response.text
    observation = obs_response.json()
    assert observation["organization_id"] == organization.id

    got = client.get(f"/api/v1/observations/{observation['id']}", headers=headers)
    assert got.status_code == 200
    assert got.json()["id"] == observation["id"]

    listed = client.get("/api/v1/observations", headers=headers)
    assert listed.status_code == 200
    assert any(o["id"] == observation["id"] for o in listed.json())

    proposal_response = client.post(
        "/api/v1/proposals",
        headers=headers,
        json={
            "project_id": project.id,
            "field_id": field.id,
            "observation_id": observation["id"],
            "title": "Irrigate field 1",
            "data": {"recommendation": "irrigate"},
        },
    )
    assert proposal_response.status_code == 201, proposal_response.text
    proposal = proposal_response.json()
    assert proposal["status"] == "draft"

    submitted = client.post(f"/api/v1/proposals/{proposal['id']}/submit", headers=headers, json={})
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "pending_review"

    # A plain reviewer key is allowed to approve (membership role reviewer).
    approved = client.post(f"/api/v1/proposals/{proposal['id']}/approve", headers=headers, json={})
    assert approved.status_code == 200, approved.text
    work_order = approved.json()
    assert work_order["proposal_id"] == proposal["id"]
    assert work_order["status"] == "requested"

    wo_got = client.get(f"/api/v1/work-orders/{work_order['id']}", headers=headers)
    assert wo_got.status_code == 200

    wo_listed = client.get("/api/v1/work-orders", headers=headers)
    assert wo_listed.status_code == 200
    assert any(w["id"] == work_order["id"] for w in wo_listed.json())

    evidence_response = client.post(
        f"/api/v1/work-orders/{work_order['id']}/evidence",
        headers=headers,
        json={"evidence_type": "photo", "data": {"url": "https://example.com/irrigated.jpg"}},
    )
    assert evidence_response.status_code == 201, evidence_response.text
    assert evidence_response.json()["work_order_id"] == work_order["id"]

    completed = client.post(
        f"/api/v1/work-orders/{work_order['id']}/complete", headers=headers, json={}
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    learning_response = client.post(
        f"/api/v1/work-orders/{work_order['id']}/learning",
        headers=headers,
        json={
            "summary": "Irrigation resolved the soil-moisture deficit",
            "data": {"before": 12, "after": 38},
            "outcome": "successful",
        },
    )
    assert learning_response.status_code == 201, learning_response.text
    assert learning_response.json()["work_order_id"] == work_order["id"]

    timeline = client.get(f"/api/v1/fields/{field.id}/timeline", headers=headers)
    assert timeline.status_code == 200
    body = timeline.json()
    assert body["field_id"] == field.id
    entry_types = [entry["entry_type"] for entry in body["entries"]]
    assert set(entry_types) == {
        "observation",
        "proposal",
        "proposal_review",
        "work_order",
        "evidence",
        "learning",
    }
    # Entries are ordered by occurred_at (ISO8601 strings sort lexicographically).
    occurred_ats = [entry["occurred_at"] for entry in body["entries"]]
    assert occurred_ats == sorted(occurred_ats)

    events = client.get("/api/v1/events", headers=headers)
    assert events.status_code == 200
    event_types = {event["event_type"] for event in events.json()}
    assert "openroots.observation.created" in event_types
    assert "openroots.work_order.requested" in event_types

    filtered = client.get("/api/v1/events?event_type_prefix=openroots.proposal", headers=headers)
    assert filtered.status_code == 200
    assert all(event["event_type"].startswith("openroots.proposal") for event in filtered.json())
    assert len(filtered.json()) > 0


def test_reject_and_request_changes_transitions_via_http(
    client: TestClient, project: Project, field: Field, reviewer_api_key: str
) -> None:
    headers = _auth(reviewer_api_key)

    def make_pending_proposal() -> dict[str, object]:
        created = client.post(
            "/api/v1/proposals",
            headers=headers,
            json={"project_id": project.id, "field_id": field.id, "title": "T", "data": {}},
        ).json()
        client.post(f"/api/v1/proposals/{created['id']}/submit", headers=headers, json={})
        return created

    rejected_proposal = make_pending_proposal()
    rejected = client.post(
        f"/api/v1/proposals/{rejected_proposal['id']}/reject",
        headers=headers,
        json={"reason": "not viable"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    changes_proposal = make_pending_proposal()
    changes = client.post(
        f"/api/v1/proposals/{changes_proposal['id']}/request-changes",
        headers=headers,
        json={"notes": "add a soil test"},
    )
    assert changes.status_code == 200
    assert changes.json()["status"] == "changes_requested"


def test_invalid_state_transition_returns_409(
    client: TestClient, project: Project, field: Field, reviewer_api_key: str
) -> None:
    headers = _auth(reviewer_api_key)
    created = client.post(
        "/api/v1/proposals",
        headers=headers,
        json={"project_id": project.id, "field_id": field.id, "title": "T", "data": {}},
    ).json()
    # draft cannot go straight to approved.
    response = client.post(f"/api/v1/proposals/{created['id']}/approve", headers=headers, json={})
    assert response.status_code == 409


def test_unknown_proposal_id_returns_404(client: TestClient, reviewer_api_key: str) -> None:
    headers = _auth(reviewer_api_key)
    response = client.get("/api/v1/proposals/does-not-exist", headers=headers)
    assert response.status_code == 404


def test_missing_bearer_token_returns_401(client: TestClient) -> None:
    response = client.get("/api/v1/proposals")
    assert response.status_code == 401


def test_invalid_bearer_token_returns_401(client: TestClient) -> None:
    response = client.get("/api/v1/proposals", headers=_auth("not-a-real-token"))
    assert response.status_code == 401

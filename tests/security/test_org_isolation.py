"""B4: an org A API key can never read or act on org B's resources. Every
cross-org lookup comes back 404 (never 403), so existence never leaks across
an organization boundary."""

from __future__ import annotations

from fastapi.testclient import TestClient
from openroots_api.models import Field, Organization, Project


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_org_a_cannot_read_org_b_proposal(
    client: TestClient,
    org_a_reviewer_token: str,
    org_b_reviewer_token: str,
    project_b: Project,
) -> None:
    created = client.post(
        "/api/v1/proposals",
        headers=_auth(org_b_reviewer_token),
        json={"project_id": project_b.id, "title": "Org B proposal", "data": {}},
    ).json()

    response = client.get(f"/api/v1/proposals/{created['id']}", headers=_auth(org_a_reviewer_token))
    assert response.status_code == 404


def test_org_a_cannot_approve_org_b_proposal(
    client: TestClient,
    org_a_reviewer_token: str,
    org_b_reviewer_token: str,
    project_b: Project,
) -> None:
    created = client.post(
        "/api/v1/proposals",
        headers=_auth(org_b_reviewer_token),
        json={"project_id": project_b.id, "title": "Org B proposal", "data": {}},
    ).json()
    client.post(
        f"/api/v1/proposals/{created['id']}/submit", headers=_auth(org_b_reviewer_token), json={}
    )

    response = client.post(
        f"/api/v1/proposals/{created['id']}/approve",
        headers=_auth(org_a_reviewer_token),
        json={},
    )
    assert response.status_code == 404


def test_org_a_cannot_read_or_complete_org_b_work_order(
    client: TestClient,
    org_a_reviewer_token: str,
    org_b_reviewer_token: str,
    project_b: Project,
) -> None:
    proposal = client.post(
        "/api/v1/proposals",
        headers=_auth(org_b_reviewer_token),
        json={"project_id": project_b.id, "title": "Org B proposal", "data": {}},
    ).json()
    client.post(
        f"/api/v1/proposals/{proposal['id']}/submit", headers=_auth(org_b_reviewer_token), json={}
    )
    work_order = client.post(
        f"/api/v1/proposals/{proposal['id']}/approve",
        headers=_auth(org_b_reviewer_token),
        json={},
    ).json()

    response = client.get(
        f"/api/v1/work-orders/{work_order['id']}", headers=_auth(org_a_reviewer_token)
    )
    assert response.status_code == 404

    complete_response = client.post(
        f"/api/v1/work-orders/{work_order['id']}/complete",
        headers=_auth(org_a_reviewer_token),
        json={},
    )
    assert complete_response.status_code == 404


def test_org_a_events_list_excludes_org_b_events(
    client: TestClient,
    org_a: Organization,
    org_a_reviewer_token: str,
    org_b_reviewer_token: str,
    project_b: Project,
) -> None:
    client.post(
        "/api/v1/proposals",
        headers=_auth(org_b_reviewer_token),
        json={"project_id": project_b.id, "title": "Org B proposal", "data": {}},
    )

    response = client.get("/api/v1/events", headers=_auth(org_a_reviewer_token))
    assert response.status_code == 200
    assert all(event["organization_id"] == org_a.id for event in response.json())


def test_org_a_cannot_read_org_b_field_timeline(
    client: TestClient, org_a_reviewer_token: str, field_b: Field
) -> None:
    response = client.get(
        f"/api/v1/fields/{field_b.id}/timeline", headers=_auth(org_a_reviewer_token)
    )
    assert response.status_code == 404

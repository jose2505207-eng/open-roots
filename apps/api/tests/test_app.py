from fastapi.testclient import TestClient
from openroots_api import CORE_API_VERSION
from openroots_api.config import Settings
from openroots_api.main import REQUEST_ID_HEADER, create_app


def make_client() -> TestClient:
    return TestClient(create_app(settings=Settings()), raise_server_exceptions=False)


def test_health() -> None:
    response = make_client().get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready_reports_check_details_honestly() -> None:
    body = make_client().get("/ready").json()
    assert body["status"] == "ready"
    assert body["checks"]["config"] == "ok"
    assert body["checks"]["database"] == "not_checked"


def test_api_root_reports_core_api_version() -> None:
    body = make_client().get("/api/v1").json()
    assert body["core_api_version"] == CORE_API_VERSION


def test_request_id_generated_and_echoed() -> None:
    client = make_client()
    generated = client.get("/health").headers[REQUEST_ID_HEADER]
    assert len(generated) == 36  # uuid4
    echoed = client.get("/health", headers={REQUEST_ID_HEADER: "trace-me-123"})
    assert echoed.headers[REQUEST_ID_HEADER] == "trace-me-123"


def test_errors_are_structured() -> None:
    response = make_client().get("/definitely-missing")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "http_404"
    assert error["request_id"]

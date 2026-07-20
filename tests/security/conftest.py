"""Self-contained fixtures for the B4 security test suite.

Lives under the repo-root `tests/` tree (a separate pytest rootdir branch from
`apps/api/tests/`), so it cannot reuse `apps/api/tests/conftest.py` fixtures
directly; it rebuilds the minimal pieces it needs (SQLite in-memory session,
`TestClient`, two isolated organizations with API keys) using the same
`openroots_api` package the rest of the test suite exercises.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from openroots_api.actor import ActorType, MembershipRole
from openroots_api.auth import hash_api_key
from openroots_api.config import Settings, get_settings
from openroots_api.db import get_session
from openroots_api.main import create_app
from openroots_api.models import ApiKey, Base, Field, Membership, Organization, Project, User
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

KEYLINE_SECRET = "security-test-keyline-secret"
AGAVE_SECRET = "security-test-agave-secret"


@pytest.fixture()
def db_session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory: sessionmaker[Session] = sessionmaker(
        bind=engine, autoflush=False, expire_on_commit=False, future=True
    )
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def app_settings() -> Settings:
    return Settings(
        module_webhook_secrets={"keyline-studio": KEYLINE_SECRET, "agave-field": AGAVE_SECRET}
    )


@pytest.fixture()
def client(db_session: Session, app_settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings=app_settings)

    def _override_get_session() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_session] = _override_get_session
    app.dependency_overrides[get_settings] = lambda: app_settings
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _make_org(session: Session, name: str) -> Organization:
    org = Organization(name=name, slug=f"{name.lower()}-{uuid.uuid4().hex[:8]}")
    session.add(org)
    session.commit()
    session.refresh(org)
    return org


def _make_project(session: Session, organization: Organization) -> Project:
    project = Project(organization_id=organization.id, name="Block")
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


def _make_field(session: Session, organization: Organization, project: Project) -> Field:
    field = Field(organization_id=organization.id, project_id=project.id, name="Field 1")
    session.add(field)
    session.commit()
    session.refresh(field)
    return field


def make_reviewer_token(session: Session, organization: Organization) -> str:
    user = User(email=f"{uuid.uuid4().hex[:8]}@example.com", display_name="Reviewer")
    session.add(user)
    session.flush()
    membership = Membership(
        organization_id=organization.id, user_id=user.id, role=MembershipRole.REVIEWER.value
    )
    session.add(membership)
    session.commit()
    token = f"tok-{uuid.uuid4().hex}"
    api_key = ApiKey(
        organization_id=organization.id,
        user_id=user.id,
        actor_type=ActorType.USER.value,
        key_hash=hash_api_key(token),
    )
    session.add(api_key)
    session.commit()
    return token


def make_service_token(session: Session, organization: Organization) -> str:
    token = f"tok-{uuid.uuid4().hex}"
    api_key = ApiKey(
        organization_id=organization.id,
        user_id=None,
        actor_type=ActorType.SERVICE.value,
        key_hash=hash_api_key(token),
    )
    session.add(api_key)
    session.commit()
    return token


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def org_a(db_session: Session) -> Organization:
    return _make_org(db_session, "OrgA")


@pytest.fixture()
def org_b(db_session: Session) -> Organization:
    return _make_org(db_session, "OrgB")


@pytest.fixture()
def project_a(db_session: Session, org_a: Organization) -> Project:
    return _make_project(db_session, org_a)


@pytest.fixture()
def field_a(db_session: Session, org_a: Organization, project_a: Project) -> Field:
    return _make_field(db_session, org_a, project_a)


@pytest.fixture()
def project_b(db_session: Session, org_b: Organization) -> Project:
    return _make_project(db_session, org_b)


@pytest.fixture()
def field_b(db_session: Session, org_b: Organization, project_b: Project) -> Field:
    return _make_field(db_session, org_b, project_b)


@pytest.fixture()
def org_a_reviewer_token(db_session: Session, org_a: Organization) -> str:
    return make_reviewer_token(db_session, org_a)


@pytest.fixture()
def org_b_reviewer_token(db_session: Session, org_b: Organization) -> str:
    return make_reviewer_token(db_session, org_b)


@pytest.fixture()
def org_a_service_token(db_session: Session, org_a: Organization) -> str:
    return make_service_token(db_session, org_a)

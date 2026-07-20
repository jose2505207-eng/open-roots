from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from openroots_api.actor import ActorContext, ActorType, MembershipRole
from openroots_api.auth import hash_api_key
from openroots_api.config import Settings, get_settings
from openroots_api.db import get_session
from openroots_api.main import create_app
from openroots_api.models import ApiKey, Base, Field, Membership, Organization, Project, User
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def db_session() -> Iterator[Session]:
    """SQLite in-memory engine (D2): no external service required for `make test`."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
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
def organization(db_session: Session) -> Organization:
    org = Organization(name="Acme Farms", slug=f"acme-farms-{uuid.uuid4().hex[:8]}")
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)
    return org


@pytest.fixture()
def project(db_session: Session, organization: Organization) -> Project:
    proj = Project(organization_id=organization.id, name="North Block")
    db_session.add(proj)
    db_session.commit()
    db_session.refresh(proj)
    return proj


@pytest.fixture()
def field(db_session: Session, organization: Organization, project: Project) -> Field:
    fld = Field(organization_id=organization.id, project_id=project.id, name="Field 1")
    db_session.add(fld)
    db_session.commit()
    db_session.refresh(fld)
    return fld


def make_member(
    session: Session, organization: Organization, role: MembershipRole
) -> tuple[User, Membership]:
    user = User(email=f"{uuid.uuid4().hex[:8]}@example.com", display_name="Test User")
    session.add(user)
    session.flush()
    membership = Membership(organization_id=organization.id, user_id=user.id, role=role.value)
    session.add(membership)
    session.commit()
    session.refresh(user)
    session.refresh(membership)
    return user, membership


@pytest.fixture()
def reviewer_actor(db_session: Session, organization: Organization) -> ActorContext:
    user, _ = make_member(db_session, organization, MembershipRole.REVIEWER)
    return ActorContext(type=ActorType.USER, id=user.id, role=MembershipRole.REVIEWER)


@pytest.fixture()
def admin_actor(db_session: Session, organization: Organization) -> ActorContext:
    user, _ = make_member(db_session, organization, MembershipRole.ADMIN)
    return ActorContext(type=ActorType.USER, id=user.id, role=MembershipRole.ADMIN)


@pytest.fixture()
def member_actor(db_session: Session, organization: Organization) -> ActorContext:
    user, _ = make_member(db_session, organization, MembershipRole.MEMBER)
    return ActorContext(type=ActorType.USER, id=user.id, role=MembershipRole.MEMBER)


@pytest.fixture()
def service_actor() -> ActorContext:
    return ActorContext(type=ActorType.SERVICE, id="keyline-studio-worker")


def make_api_key(
    session: Session,
    organization: Organization,
    *,
    actor_type: ActorType = ActorType.USER,
    user_id: str | None = None,
) -> tuple[str, ApiKey]:
    """Creates an `ApiKey` row and returns `(raw_bearer_token, api_key)`. Slice
    B has no key-issuance endpoint, so HTTP-layer tests build keys directly."""
    token = f"test-token-{uuid.uuid4().hex}"
    api_key = ApiKey(
        organization_id=organization.id,
        user_id=user_id,
        actor_type=actor_type.value,
        key_hash=hash_api_key(token),
    )
    session.add(api_key)
    session.commit()
    session.refresh(api_key)
    return token, api_key


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def reviewer_api_key(
    db_session: Session, organization: Organization, reviewer_actor: ActorContext
) -> str:
    token, _ = make_api_key(
        db_session, organization, actor_type=ActorType.USER, user_id=reviewer_actor.id
    )
    return token


@pytest.fixture()
def admin_api_key(
    db_session: Session, organization: Organization, admin_actor: ActorContext
) -> str:
    token, _ = make_api_key(
        db_session, organization, actor_type=ActorType.USER, user_id=admin_actor.id
    )
    return token


@pytest.fixture()
def member_api_key(
    db_session: Session, organization: Organization, member_actor: ActorContext
) -> str:
    token, _ = make_api_key(
        db_session, organization, actor_type=ActorType.USER, user_id=member_actor.id
    )
    return token


@pytest.fixture()
def service_api_key(db_session: Session, organization: Organization) -> str:
    token, _ = make_api_key(db_session, organization, actor_type=ActorType.SERVICE)
    return token


@pytest.fixture()
def app_settings() -> Settings:
    return Settings(
        module_webhook_secrets={
            "keyline-studio": "test-keyline-secret",
            "agave-field": "test-agave-secret",
        }
    )


@pytest.fixture()
def client(db_session: Session, app_settings: Settings) -> Iterator[TestClient]:
    """FastAPI `TestClient` wired to the same in-memory `db_session` the other
    fixtures use, so HTTP-layer tests can set up state via the ORM/service
    layer and assert on it via the API (and vice versa)."""
    app = create_app(settings=app_settings)

    def _override_get_session() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_session] = _override_get_session
    app.dependency_overrides[get_settings] = lambda: app_settings
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()

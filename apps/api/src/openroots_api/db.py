"""SQLAlchemy engine/session wiring.

Synchronous SQLAlchemy 2 (ADR decision D1): a single engine built from
``settings.database_url``, a `sessionmaker` factory, and the shared declarative
`Base` every ORM model inherits from. Tests build their own SQLite in-memory
engine (see `apps/api/tests/conftest.py`) rather than reusing `get_engine()`, so
`make test` never requires Postgres.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from openroots_api.config import Settings, get_settings


class Base(DeclarativeBase):
    """Shared declarative base for every Open Roots core ORM model."""


def build_engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True, future=True)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    settings: Settings = get_settings()
    return build_engine(settings.database_url)


def build_sessionmaker(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


@lru_cache(maxsize=1)
def get_sessionmaker() -> sessionmaker[Session]:
    return build_sessionmaker(get_engine())


def get_session() -> Iterator[Session]:
    """FastAPI-dependency-shaped session generator (wired up in Slice B)."""
    session_factory = get_sessionmaker()
    session = session_factory()
    try:
        yield session
    finally:
        session.close()

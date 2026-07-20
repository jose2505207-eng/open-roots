"""Alembic environment for the Open Roots core schema (A8).

Migrations target PostgreSQL (D2); the deterministic, network-free check is
offline SQL generation:

    .venv/bin/alembic upgrade head --sql

which never opens a database connection. `prepend_sys_path = apps/api/src` in
`alembic.ini` makes `openroots_api` importable so the database URL and the ORM
metadata come from the exact same source the API uses.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from openroots_api.config import get_settings
from openroots_api.models import Base
from sqlalchemy import engine_from_config, pool

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Importing openroots_api.models registers every table on Base.metadata (A3).
target_metadata = Base.metadata

config.set_main_option("sqlalchemy.url", get_settings().database_url)


def run_migrations_offline() -> None:
    """Emit SQL without opening a connection (`alembic upgrade head --sql`)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live database connection."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

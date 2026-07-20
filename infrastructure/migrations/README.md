# Alembic migrations (core schema)

`env.py` imports `openroots_api.models` (so every ORM table registers on
`Base.metadata`) and reads the database URL from `openroots_api.config`, the
same settings source the API uses. Configuration (`script_location`,
`sqlalchemy.url` placeholder, logging) lives in `alembic.ini` at the repo root.

Common commands (run from the repo root):

```
.venv/bin/alembic revision --autogenerate -m "message"   # new revision
.venv/bin/alembic upgrade head                            # apply against OPENROOTS_DATABASE_URL
.venv/bin/alembic upgrade head --sql                       # offline check: emit SQL, no DB connection required
```

Per-module migration ordering/branches (ADR-0007) land when the module
registry does (Phase 3).

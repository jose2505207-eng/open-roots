"""A8: `alembic upgrade head --sql` (offline mode) succeeds and never opens a
database connection — this is the deterministic migration check for CI/verify.sh.

Equivalent shell command: `.venv/bin/alembic upgrade head --sql` from the repo root.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_alembic_offline_upgrade_head_sql_succeeds() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "CREATE TABLE organizations" in result.stdout
    assert "CREATE TABLE event_outbox" in result.stdout
    assert "CREATE TABLE module_event_inbox" in result.stdout

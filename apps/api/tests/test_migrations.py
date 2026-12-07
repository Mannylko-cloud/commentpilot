"""Proves the Alembic migration really creates the schema on a fresh database."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from cryptography.fernet import Fernet

API_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_TABLES = {
    "users",
    "user_sessions",
    "ig_accounts",
    "permission_states",
    "automations",
    "keyword_rules",
    "events",
    "actions",
    "bookings",
    "audit_log",
}


def test_alembic_upgrade_head_creates_schema(tmp_path: Path) -> None:
    db_path = tmp_path / "migration-check.db"
    env = {
        **os.environ,
        "APP_ENV": "development",
        "SESSION_SECRET": "migration-test-secret-0123456789",
        "TOKEN_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        "DATABASE_URL": f"sqlite+aiosqlite:///{db_path}",
    }

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=API_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert db_path.exists()

    connection = sqlite3.connect(db_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='table'"
            )
        }
        version = connection.execute("select version_num from alembic_version").fetchone()
        automation_columns = {
            row[1]
            for row in connection.execute("pragma table_info(automations)")
        }
    finally:
        connection.close()

    assert EXPECTED_TABLES.issubset(tables)
    assert "user_id" in automation_columns
    assert version is not None and version[0] == "9f2c1b7a4d10"

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect


ROOT = Path(__file__).resolve().parents[1]


def _alembic(env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_migration_upgrade_downgrade_upgrade(tmp_path: Path):
    database = tmp_path / "migration.db"
    url = f"sqlite:///{database}"
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(ROOT / "src"), "ATL_DATABASE_URL": url})

    first = _alembic(env, "upgrade", "head")
    assert first.returncode == 0, first.stdout + first.stderr
    drift = _alembic(env, "check")
    assert drift.returncode == 0, drift.stdout + drift.stderr
    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    assert {"identities", "groups", "license_entitlements", "tickets", "workflow_runs"} <= tables
    assert {
        "applications",
        "event_hooks",
        "webhook_receivers",
        "webhook_deliveries",
        "automation_workflows",
        "microsoft_license_skus",
        "managed_devices",
        "sign_in_records",
        "purview_audit_queries",
        "purview_audit_records",
        "service_health_issues",
        "message_center_posts",
        "cato_sites",
        "cato_events",
        "cato_audit_records",
    } <= tables
    engine.dispose()

    down = _alembic(env, "downgrade", "base")
    assert down.returncode == 0, down.stdout + down.stderr
    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    assert tables == {"alembic_version"} or tables == set()
    engine.dispose()

    second = _alembic(env, "upgrade", "head")
    assert second.returncode == 0, second.stdout + second.stderr
    engine = create_engine(url)
    restored = set(inspect(engine).get_table_names())
    assert "license_snapshots" in restored
    assert "purview_audit_queries" in restored
    assert "cato_sites" in restored
    engine.dispose()

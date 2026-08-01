from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.settings import Settings


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    return Settings(
        environment="test",
        database_url=f"sqlite:///{data_dir / 'lab.db'}",
        data_dir=data_dir,
        evidence_dir=data_dir / "evidence",
        scenario_dir=ROOT / "scenarios",
        auth_mode="disabled",
        auto_seed=True,
        auto_seed_scenario="license-normal",
        default_page_size=200,
        retry_max_attempts=3,
        retry_base_seconds=0,
    )


@pytest.fixture
def app(settings: Settings):
    application = create_app(settings)
    application.state.db.create_all()
    yield application
    application.state.db.engine.dispose()


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client

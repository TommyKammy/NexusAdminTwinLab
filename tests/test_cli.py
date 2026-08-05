from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import create_engine, inspect
from typer.testing import CliRunner

from nexus_admin_twin_lab.cli import app
from nexus_admin_twin_lab.settings import get_settings


ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()


def _configure(monkeypatch, tmp_path: Path) -> None:
    data_dir = tmp_path / "cli"
    monkeypatch.setenv("ATL_DATABASE_URL", f"sqlite:///{data_dir / 'lab.db'}")
    monkeypatch.setenv("ATL_DATA_DIR", str(data_dir))
    monkeypatch.setenv("ATL_EVIDENCE_DIR", str(data_dir / "evidence"))
    monkeypatch.setenv("ATL_SCENARIO_DIR", str(ROOT / "scenarios"))
    monkeypatch.setenv("ATL_RETRY_BASE_SECONDS", "0")
    get_settings.cache_clear()


def test_cli_seed_run_evaluate_and_verify(monkeypatch, tmp_path: Path):
    _configure(monkeypatch, tmp_path)
    init = runner.invoke(app, ["init-db"])
    assert init.exit_code == 0, init.output
    assert "initialized" in init.output
    engine = create_engine(get_settings().database_url)
    assert "alembic_version" in inspect(engine).get_table_names()
    engine.dispose()

    seeded = runner.invoke(app, ["seed", "license-critical", "--force"])
    assert seeded.exit_code == 0, seeded.output
    assert "scenario_run_id" in seeded.output

    run = runner.invoke(app, ["run-sentinel", "--triggered-by", "pytest-cli"])
    assert run.exit_code == 0, run.output
    payload = json.loads(run.output)
    assert payload["status"] == "succeeded"
    evidence_path = payload["evidence_path"]

    verify = runner.invoke(app, ["verify-evidence", evidence_path])
    assert verify.exit_code == 0, verify.output
    assert json.loads(verify.output)["valid"] is True

    output_dir = tmp_path / "evaluation"
    evaluation = runner.invoke(app, ["evaluate", "--scenario", "license-boundary-5-percent", "--output-dir", str(output_dir)])
    assert evaluation.exit_code == 0, evaluation.output
    assert "PASS" in evaluation.output
    assert (output_dir / "evaluation-report.json").is_file()
    assert (output_dir / "evaluation-report.md").is_file()


def test_cli_generate_ledger(monkeypatch, tmp_path: Path):
    _configure(monkeypatch, tmp_path)
    output = tmp_path / "ledger.xlsx"
    result = runner.invoke(app, ["generate-ledger", "--output", str(output)])
    assert result.exit_code == 0, result.output
    assert output.is_file()
    assert output.stat().st_size > 1000

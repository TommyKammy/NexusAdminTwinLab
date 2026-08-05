from __future__ import annotations

import asyncio
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

import typer
import uvicorn
from alembic import command
from alembic.config import Config

from .db import Database
from .evaluation import EvaluationService
from .evidence import EvidenceService
from .ledger import build_ledger_xlsx
from .outbox_publisher import run_publisher
from .scenario import ScenarioService
from .settings import Settings, get_settings
from .workflow import LicenseCapacitySentinel

app = typer.Typer(help="Nexus Admin Twin Lab command line")


@contextmanager
def _db() -> Generator[tuple[Database, Settings], None, None]:
    settings = get_settings()
    settings.ensure_directories()
    db = Database(settings.database_url)
    try:
        yield db, settings
    finally:
        db.engine.dispose()


def _alembic_config() -> Config:
    candidates = (Path(__file__).resolve().parents[2] / "alembic.ini", Path.cwd() / "alembic.ini")
    for candidate in candidates:
        if candidate.is_file():
            return Config(str(candidate))
    raise RuntimeError("alembic.ini was not found; run this command from the project root")


@app.command("init-db")
def init_db() -> None:
    settings = get_settings()
    settings.ensure_directories()
    command.upgrade(_alembic_config(), "head")
    typer.echo(f"initialized {settings.database_url} at Alembic head")


@app.command()
def seed(
    name: str = typer.Argument("license-normal", help="Scenario name"),
    force: bool = typer.Option(True, "--force/--no-force"),
) -> None:
    with _db() as (db, settings):
        with db.session() as session:
            run = ScenarioService(settings.scenario_dir).activate(session, name, force=force)
            typer.echo(
                json.dumps(
                    {"scenario_run_id": run.id, "summary": run.summary},
                    ensure_ascii=False,
                    indent=2,
                )
            )


@app.command("run-sentinel")
def run_sentinel(triggered_by: str = "cli") -> None:
    with _db() as (db, settings):
        with db.session() as session:
            scenario = ScenarioService(settings.scenario_dir).current_name(session)
            run = LicenseCapacitySentinel(session, settings).run(
                triggered_by=triggered_by,
                scenario_name=scenario,
            )
            typer.echo(
                json.dumps(
                    {
                        "run_id": run.id,
                        "status": run.status,
                        "retry_count": run.retry_count,
                        "result": run.result,
                        "evidence_path": run.evidence_path,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )


@app.command("publish-outbox")
def publish_outbox(
    once: bool = typer.Option(False, "--once", help="Drain the current outbox and exit"),
    idle_seconds: float = typer.Option(0.5, min=0.05),
) -> None:
    """Publish committed outbox rows to NATS JetStream."""
    with _db() as (db, settings):
        count = asyncio.run(
            run_publisher(
                db,
                settings.nats_url,
                once=once,
                idle_seconds=idle_seconds,
            )
        )
        if once:
            typer.echo(json.dumps({"published_count": count}))


@app.command()
def evaluate(
    all: bool = typer.Option(False, "--all", help="Evaluate all MVP scenarios"),
    scenario: str | None = typer.Option(None, help="Evaluate one scenario"),
    output_dir: Path = typer.Option(Path("artifacts/evaluation")),
) -> None:
    del all  # All MVP scenarios are the default when --scenario is omitted.
    with _db() as (db, settings):
        service = EvaluationService(settings)
        with db.session() as session:
            if scenario:
                result = service.evaluate_scenario(session, scenario)
                report = {
                    "schema": "nexus.admin-twin.evaluation/v1",
                    "generated_at": __import__("datetime").datetime.now(
                        __import__("datetime").timezone.utc
                    ).isoformat(),
                    "version": settings.app_version,
                    "passed": result["passed"],
                    "scenario_count": 1,
                    "passed_count": 1 if result["passed"] else 0,
                    "failed_count": 0 if result["passed"] else 1,
                    "results": [result],
                }
            else:
                report = service.evaluate_all(session)
            json_path, md_path = service.write_report(report, output_dir)
        typer.echo(f"{'PASS' if report['passed'] else 'FAIL'}: {json_path} / {md_path}")
        if not report["passed"]:
            raise typer.Exit(code=1)


@app.command("generate-ledger")
def generate_ledger(output: Path = Path("data/fixtures/license-ledger.xlsx")) -> None:
    rows = [
        {
            "SystemId": "cato",
            "OktaGroup": "App_Cato",
            "SKU": "CATO_SDP_USER",
            "PurchasedQuantity": 500,
            "CriticalThresholdPercent": 5,
            "Owner": "IT Infrastructure",
            "LastConfirmedAt": "2026-07-31T00:00:00+09:00",
        },
        {
            "SystemId": "box",
            "OktaGroup": "App_Box",
            "SKU": "BOX_ENTERPRISE_USER",
            "PurchasedQuantity": 900,
            "CriticalThresholdPercent": 5,
            "Owner": "IT Infrastructure",
            "LastConfirmedAt": "2026-07-31T00:00:00+09:00",
        },
        {
            "SystemId": "zoom",
            "OktaGroup": "App_Zoom",
            "SKU": "ZOOM_WORKPLACE",
            "PurchasedQuantity": 1000,
            "CriticalThresholdPercent": 5,
            "Owner": "IT Infrastructure",
            "LastConfirmedAt": "2026-07-31T00:00:00+09:00",
        },
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(build_ledger_xlsx(rows))
    typer.echo(str(output))


@app.command("verify-evidence")
def verify_evidence(path: Path) -> None:
    valid, errors = EvidenceService.verify(path)
    typer.echo(json.dumps({"valid": valid, "errors": errors}, ensure_ascii=False, indent=2))
    if not valid:
        raise typer.Exit(code=1)


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8080, reload: bool = False) -> None:
    uvicorn.run(
        "nexus_admin_twin_lab.app:create_app",
        factory=True,
        host=host,
        port=port,
        reload=reload,
    )

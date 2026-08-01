from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .evidence import EvidenceService
from .models import Ticket
from .scenario import ScenarioService
from .settings import Settings
from .workflow import LicenseCapacitySentinel


class EvaluationService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.scenarios = ScenarioService(settings.scenario_dir)

    def evaluate_scenario(self, session: Session, name: str) -> dict[str, Any]:
        definition = self.scenarios.load(name)
        expected = definition.get("expected", {})
        scenario_run = self.scenarios.activate(session, name, force=True)
        workflow = LicenseCapacitySentinel(session, self.settings)
        run = workflow.run(triggered_by="automated-evaluation", scenario_name=name)
        session.flush()
        actual_systems = {row["system_id"]: row for row in run.result.get("systems", [])}
        ticket_count = session.scalar(select(func.count()).select_from(Ticket)) or 0
        checks: list[dict[str, Any]] = []

        def check(check_id: str, actual: Any, expected_value: Any) -> None:
            checks.append(
                {
                    "id": check_id,
                    "passed": actual == expected_value,
                    "actual": actual,
                    "expected": expected_value,
                }
            )

        if "workflow_status" in expected:
            check("workflow_status", run.status, expected["workflow_status"])
        if "ticket_count" in expected:
            check("ticket_count", ticket_count, expected["ticket_count"])
        if "min_retry_count" in expected:
            checks.append(
                {
                    "id": "min_retry_count",
                    "passed": run.retry_count >= int(expected["min_retry_count"]),
                    "actual": run.retry_count,
                    "expected": f">={expected['min_retry_count']}",
                }
            )
        for system_id, system_expected in expected.get("systems", {}).items():
            actual = actual_systems.get(system_id)
            checks.append(
                {
                    "id": f"system_exists:{system_id}",
                    "passed": actual is not None,
                    "actual": bool(actual),
                    "expected": True,
                }
            )
            if actual:
                for field, value in system_expected.items():
                    check(f"{system_id}.{field}", actual.get(field), value)
        if "data_quality_count" in expected:
            check("data_quality_count", len(run.result.get("data_quality", [])), expected["data_quality_count"])
        evidence_valid, evidence_errors = EvidenceService.verify(Path(run.evidence_path or ""))
        if expected.get("evidence_valid") is not None:
            check("evidence_valid", evidence_valid, bool(expected["evidence_valid"]))
        return {
            "scenario": name,
            "scenario_run_id": scenario_run.id,
            "workflow_run_id": run.id,
            "passed": all(item["passed"] for item in checks),
            "checks": checks,
            "workflow_status": run.status,
            "retry_count": run.retry_count,
            "ticket_count": ticket_count,
            "evidence_path": run.evidence_path,
            "evidence_errors": evidence_errors,
        }

    def evaluate_all(self, session: Session, *, tags: set[str] | None = None) -> dict[str, Any]:
        selected = []
        for item in self.scenarios.list():
            item_tags = set(item.get("tags", []))
            if tags and not (tags & item_tags):
                continue
            if "mvp" not in item_tags:
                continue
            selected.append(item["name"])
        results = [self.evaluate_scenario(session, name) for name in selected]
        return {
            "schema": "nexus.admin-twin.evaluation/v1",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "version": self.settings.app_version,
            "passed": all(item["passed"] for item in results),
            "scenario_count": len(results),
            "passed_count": sum(1 for item in results if item["passed"]),
            "failed_count": sum(1 for item in results if not item["passed"]),
            "results": results,
        }

    @staticmethod
    def write_report(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "evaluation-report.json"
        md_path = output_dir / "evaluation-report.md"
        json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        lines = [
            "# Nexus Admin Twin Lab Automated Evaluation",
            "",
            f"- Generated: {report['generated_at']}",
            f"- Version: {report['version']}",
            f"- Overall: {'PASS' if report['passed'] else 'FAIL'}",
            f"- Scenarios: {report['passed_count']}/{report['scenario_count']} passed",
            "",
            "| Scenario | Result | Workflow | Retries | Tickets |",
            "|---|---|---|---:|---:|",
        ]
        for result in report["results"]:
            lines.append(
                f"| {result['scenario']} | {'PASS' if result['passed'] else 'FAIL'} | "
                f"{result['workflow_status']} | {result['retry_count']} | {result['ticket_count']} |"
            )
        lines.extend(["", "## Checks", ""])
        for result in report["results"]:
            lines.extend([f"### {result['scenario']}", ""])
            for check in result["checks"]:
                lines.append(
                    f"- {'PASS' if check['passed'] else 'FAIL'} `{check['id']}`: "
                    f"actual=`{check['actual']}`, expected=`{check['expected']}`"
                )
            lines.append("")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return json_path, md_path

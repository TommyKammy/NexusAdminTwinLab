from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AuditEntry, LicenseSnapshot, Ticket, WorkflowRun


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if is_dataclass(value):
        return asdict(value)
    if hasattr(value, "__dict__"):
        return value.__dict__
    return str(value)


def _write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, default=_json_default) + "\n",
        encoding="utf-8",
    )


def _write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for value in values:
            handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True, default=_json_default) + "\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class EvidenceService:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write_license_run(self, session: Session, run: WorkflowRun) -> Path:
        run_dir = self.root / run.id
        run_dir.mkdir(parents=True, exist_ok=True)
        snapshots = session.scalars(
            select(LicenseSnapshot).where(LicenseSnapshot.run_id == run.id).order_by(LicenseSnapshot.system_id)
        ).all()
        audits = session.scalars(
            select(AuditEntry).where(AuditEntry.run_id == run.id).order_by(AuditEntry.created_at, AuditEntry.id)
        ).all()
        ticket_ids = sorted({int(item["ticket_id"]) for item in run.result.get("systems", []) if item.get("ticket_id")})
        tickets = [session.get(Ticket, ticket_id) for ticket_id in ticket_ids]
        tickets = [ticket for ticket in tickets if ticket is not None]

        input_summary = {
            "workflow": run.workflow,
            "scenario": run.scenario_name,
            "triggered_by": run.triggered_by,
            "started_at": run.started_at,
        }
        _write_json(run_dir / "input-summary.json", input_summary)
        _write_json(run_dir / "result.json", run.result)
        _write_jsonl(
            run_dir / "snapshots.jsonl",
            [
                {
                    "id": row.id,
                    "system_id": row.system_id,
                    "okta_group": row.okta_group,
                    "purchased": row.purchased,
                    "assigned_active": row.assigned_active,
                    "remaining": row.remaining,
                    "remaining_percent": row.remaining_percent,
                    "severity": row.severity,
                    "ledger_hash": row.ledger_hash,
                    "captured_at": row.captured_at,
                }
                for row in snapshots
            ],
        )
        _write_jsonl(
            run_dir / "audit.jsonl",
            [
                {
                    "id": row.id,
                    "phase": row.phase,
                    "action": row.action,
                    "target": row.target,
                    "status": row.status,
                    "details": row.details,
                    "created_at": row.created_at,
                }
                for row in audits
            ],
        )
        _write_json(
            run_dir / "tickets.json",
            [
                {
                    "id": ticket.id,
                    "subject": ticket.subject,
                    "status": ticket.status,
                    "priority": ticket.priority,
                    "dedupe_key": ticket.dedupe_key,
                    "notes": [note.body for note in ticket.notes],
                }
                for ticket in tickets
            ],
        )
        _write_json(run_dir / "retry-log.json", run.result.get("retry_log", []))
        manifest = {
            "evidence_schema": "nexus.admin-twin.evidence/v1",
            "run_id": run.id,
            "workflow": run.workflow,
            "scenario": run.scenario_name,
            "status": run.status,
            "started_at": run.started_at,
            "completed_at": run.completed_at,
            "files": [
                "input-summary.json",
                "result.json",
                "snapshots.jsonl",
                "audit.jsonl",
                "tickets.json",
                "retry-log.json",
            ],
            "hash_algorithm": "SHA-256",
        }
        _write_json(run_dir / "manifest.json", manifest)
        hash_lines = []
        for path in sorted(p for p in run_dir.iterdir() if p.name != "sha256sums.txt"):
            hash_lines.append(f"{sha256_file(path)}  {path.name}")
        (run_dir / "sha256sums.txt").write_text("\n".join(hash_lines) + "\n", encoding="utf-8")
        return run_dir

    @staticmethod
    def verify(run_dir: Path) -> tuple[bool, list[str]]:
        errors: list[str] = []
        sums_path = run_dir / "sha256sums.txt"
        if not sums_path.exists():
            return False, ["sha256sums.txt missing"]
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            expected, name = line.split("  ", 1)
            path = run_dir / name
            if not path.exists():
                errors.append(f"missing file: {name}")
                continue
            actual = sha256_file(path)
            if actual != expected:
                errors.append(f"hash mismatch: {name}")
        return not errors, errors

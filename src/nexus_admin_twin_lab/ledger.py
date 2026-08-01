from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

from openpyxl import Workbook, load_workbook
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import LedgerImport, LicenseEntitlement


CANONICAL_COLUMNS = [
    "SystemId",
    "OktaGroup",
    "SKU",
    "PurchasedQuantity",
    "WarningThresholdPercent",
    "CriticalThresholdPercent",
    "ContractStart",
    "ContractEnd",
    "Owner",
    "LastConfirmedAt",
]
REQUIRED_COLUMNS = {"SystemId", "OktaGroup", "SKU", "PurchasedQuantity", "CriticalThresholdPercent"}


@dataclass(slots=True)
class LedgerImportResult:
    import_id: str
    status: str
    filename: str
    sha256: str
    row_count: int
    errors: list[dict[str, Any]]
    entitlements: list[dict[str, Any]]


def _parse_datetime(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time(), tzinfo=timezone.utc)
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _parse_date(value: Any) -> date | None:
    dt = _parse_datetime(value)
    return dt.date() if dt else None


def _normalize_row(raw: dict[str, Any], row_number: int) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    errors: list[dict[str, Any]] = []
    missing = [name for name in REQUIRED_COLUMNS if raw.get(name) in (None, "")]
    if missing:
        errors.append({"row": row_number, "field": ",".join(sorted(missing)), "message": "required value missing"})
        return None, errors
    try:
        purchased = int(raw["PurchasedQuantity"])
        critical = float(raw.get("CriticalThresholdPercent", 5.0))
        warning_raw = raw.get("WarningThresholdPercent")
        warning = float(warning_raw) if warning_raw not in (None, "") else None
        if purchased <= 0:
            raise ValueError("PurchasedQuantity must be greater than zero")
        if critical < 0 or critical > 100:
            raise ValueError("CriticalThresholdPercent must be between 0 and 100")
        if warning is not None and (warning < 0 or warning > 100):
            raise ValueError("WarningThresholdPercent must be between 0 and 100")
        if warning is not None and warning <= critical:
            raise ValueError("WarningThresholdPercent must be greater than CriticalThresholdPercent")
        contract_start = _parse_date(raw.get("ContractStart"))
        contract_end = _parse_date(raw.get("ContractEnd"))
        if contract_start and contract_end and contract_end < contract_start:
            raise ValueError("ContractEnd must not precede ContractStart")
        return {
            "system_id": str(raw["SystemId"]).strip().lower(),
            "okta_group": str(raw["OktaGroup"]).strip(),
            "sku": str(raw["SKU"]).strip(),
            "purchased_quantity": purchased,
            "warning_threshold_percent": warning,
            "critical_threshold_percent": critical,
            "contract_start": contract_start,
            "contract_end": contract_end,
            "owner": str(raw.get("Owner") or "").strip() or None,
            "last_confirmed_at": _parse_datetime(raw.get("LastConfirmedAt")),
        }, errors
    except (ValueError, TypeError) as exc:
        errors.append({"row": row_number, "field": "row", "message": str(exc)})
        return None, errors


def _read_xlsx(content: bytes) -> list[dict[str, Any]]:
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    rows = ws.iter_rows(values_only=True)
    try:
        headers = [str(v).strip() if v is not None else "" for v in next(rows)]
    except StopIteration:
        return []
    return [dict(zip(headers, values, strict=False)) for values in rows if any(v not in (None, "") for v in values)]


def _read_csv(content: bytes) -> list[dict[str, Any]]:
    text = content.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def parse_ledger(content: bytes, filename: str) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    sha = hashlib.sha256(content).hexdigest()
    suffix = Path(filename).suffix.lower()
    if suffix == ".xlsx":
        rows = _read_xlsx(content)
    elif suffix == ".csv":
        rows = _read_csv(content)
    else:
        return sha, [], [{"row": 0, "field": "file", "message": "only .xlsx and .csv are supported"}]
    if not rows:
        return sha, [], [{"row": 0, "field": "file", "message": "ledger contains no data rows"}]
    found = set(rows[0].keys())
    missing_columns = sorted(REQUIRED_COLUMNS - found)
    if missing_columns:
        return sha, [], [{"row": 1, "field": ",".join(missing_columns), "message": "required column missing"}]

    normalized: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    seen_systems: set[str] = set()
    seen_groups: set[str] = set()
    for index, raw in enumerate(rows, start=2):
        row, row_errors = _normalize_row(raw, index)
        errors.extend(row_errors)
        if not row:
            continue
        if row["system_id"] in seen_systems:
            errors.append({"row": index, "field": "SystemId", "message": "duplicate SystemId"})
        if row["okta_group"] in seen_groups:
            errors.append({"row": index, "field": "OktaGroup", "message": "duplicate OktaGroup"})
        seen_systems.add(row["system_id"])
        seen_groups.add(row["okta_group"])
        normalized.append(row)
    return sha, normalized, errors


def import_ledger(session: Session, *, content: bytes, filename: str) -> LedgerImportResult:
    sha, normalized, errors = parse_ledger(content, filename)
    import_id = f"ldi-{uuid4()}"
    status = "failed" if errors else "succeeded"
    record = LedgerImport(
        id=import_id,
        filename=filename,
        sha256=sha,
        status=status,
        row_count=len(normalized),
        errors=errors,
    )
    session.add(record)
    if not errors:
        existing = {e.system_id: e for e in session.scalars(select(LicenseEntitlement)).all()}
        incoming_ids: set[str] = set()
        for row in normalized:
            incoming_ids.add(row["system_id"])
            entitlement = existing.get(row["system_id"])
            if entitlement is None:
                entitlement = LicenseEntitlement(
                    id=f"lic-{row['system_id']}",
                    system_id=row["system_id"],
                    okta_group=row["okta_group"],
                    sku=row["sku"],
                    purchased_quantity=row["purchased_quantity"],
                )
                session.add(entitlement)
            for key, value in row.items():
                setattr(entitlement, key, value)
            entitlement.source_filename = filename
            entitlement.source_hash = sha
            entitlement.active = True
        for system_id, entitlement in existing.items():
            if system_id not in incoming_ids:
                entitlement.active = False
    session.flush()
    return LedgerImportResult(
        import_id=import_id,
        status=status,
        filename=filename,
        sha256=sha,
        row_count=len(normalized),
        errors=errors,
        entitlements=normalized if not errors else [],
    )


def build_ledger_xlsx(rows: Iterable[dict[str, Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Licenses"
    ws.append(CANONICAL_COLUMNS)
    for row in rows:
        ws.append([row.get(column) for column in CANONICAL_COLUMNS])
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()

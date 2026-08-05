from __future__ import annotations

import hashlib
import time
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable, TypeVar
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from .audit import AuditService
from .events import EventService
from .evidence import EvidenceService
from .faults import (
    ProviderError,
    ProviderHTTPError,
    ProviderResponseLostError,
    ProviderTimeoutError,
)
from .freshservice import FreshserviceTwinService
from .models import Group, IdempotencyRecord, LicenseEntitlement, LicenseSnapshot, Ticket, WorkflowRun
from .okta import OktaTwinService
from .settings import Settings
from .workflow_lock import (
    LockLease,
    ValkeyWorkflowLock,
    WorkflowLockBusy,
    WorkflowLockError,
    WorkflowLockUnavailable,
    workflow_lock_key,
)


T = TypeVar("T")
WORKFLOW_NAME = "license-capacity-sentinel"


PUBLIC_SYSTEM_FIELDS = (
    "system_id",
    "okta_group",
    "purchased",
    "assigned_active",
    "remaining",
    "remaining_percent",
    "severity",
    "ticket_id",
)
PUBLIC_SUMMARY_FIELDS = (
    "system_count",
    "critical_count",
    "shortage_count",
    "data_quality_count",
    "executed",
    "reason",
)


def _project_workflow_result(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    projected: dict[str, Any] = {}
    systems = value.get("systems")
    if isinstance(systems, list):
        projected["systems"] = [
            {key: system[key] for key in PUBLIC_SYSTEM_FIELDS if key in system}
            for system in systems
            if isinstance(system, dict)
        ]
    summary = value.get("summary")
    if isinstance(summary, dict):
        projected["summary"] = {
            key: summary[key]
            for key in PUBLIC_SUMMARY_FIELDS
            if key in summary
        }
    result_ref = value.get("result_ref")
    if isinstance(result_ref, str) and result_ref:
        projected["result_ref"] = result_ref
    effective_result = value.get("effective_result")
    if isinstance(effective_result, dict):
        projected["effective_result"] = _project_workflow_result(effective_result)
    return projected


def public_workflow_result(session: Session, run: WorkflowRun) -> Any:
    """Return a stable, credential-free workflow result for browser/API consumers."""
    result = _project_workflow_result(run.result)
    if result.get("effective_result") is not None:
        return result

    result_ref = result.get("result_ref")
    if not isinstance(result_ref, str) or not result_ref:
        return result

    referenced = session.get(WorkflowRun, result_ref)
    if referenced is not None:
        result["effective_result"] = _project_workflow_result(referenced.result)
    return result


def public_workflow_error(run: WorkflowRun) -> str | None:
    if run.error is None:
        return None
    if run.status == "another_execution_in_progress":
        return "workflow_lock_busy"
    if run.status == "failed_lock_unavailable":
        return "workflow_lock_unavailable"
    return "workflow_execution_failed"


def calculate_capacity_severity(
    *, purchased: int, assigned: int, critical_threshold_percent: float = 5.0
) -> tuple[int, Decimal, str]:
    if purchased <= 0:
        raise ValueError("purchased quantity must be greater than zero")
    remaining = purchased - assigned
    remaining_percent = (Decimal(remaining) * Decimal(100) / Decimal(purchased)).quantize(
        Decimal("0.000001"), rounding=ROUND_HALF_UP
    )
    if remaining < 0:
        severity = "shortage"
    elif remaining_percent < Decimal(str(critical_threshold_percent)):
        severity = "critical"
    else:
        severity = "normal"
    return remaining, remaining_percent, severity


class LicenseCapacitySentinel:
    def __init__(self, session: Session, settings: Settings, *, lock_client: Any | None = None):
        self.session = session
        self.settings = settings
        self.okta = OktaTwinService(session)
        self.freshservice = FreshserviceTwinService(session)
        self.evidence = EvidenceService(settings.evidence_dir)
        self.retry_log: list[dict[str, Any]] = []
        self.retry_count = 0
        self.lock_lease: LockLease | None = None
        self.lock_client = lock_client

    def _assert_mutation_lock(self) -> None:
        if self.settings.workflow_lock_backend == "valkey":
            if self.lock_lease is None:
                raise WorkflowLockUnavailable("ticket mutation requires an acquired Valkey lock")
            self.lock_lease.assert_owned()

    def _retry(self, operation: str, call: Callable[[], T]) -> T:
        last_error: Exception | None = None
        for attempt in range(1, self.settings.retry_max_attempts + 1):
            try:
                return call()
            except ProviderError as exc:
                last_error = exc
                if isinstance(exc, ProviderResponseLostError):
                    raise
                retryable = getattr(exc, "retryable", False)
                self.retry_log.append(
                    {
                        "operation": operation,
                        "attempt": attempt,
                        "error": type(exc).__name__,
                        "message": str(exc),
                        "retryable": retryable,
                    }
                )
                if not retryable or attempt >= self.settings.retry_max_attempts:
                    raise
                self.retry_count += 1
                retry_after = getattr(exc, "retry_after_seconds", None)
                delay = retry_after if retry_after is not None else self.settings.retry_base_seconds * (2 ** (attempt - 1))
                if delay:
                    time.sleep(delay)
        assert last_error is not None
        raise last_error

    def _active_group_member_count(self, group_name: str) -> int:
        group = self.okta.get_group(group_name)
        if not group:
            raise ProviderHTTPError(404, f"Okta group not found: {group_name}")
        cursor: str | None = None
        count = 0
        page_guard = 0
        while True:
            page_guard += 1
            if page_guard > 100_000:
                raise RuntimeError("pagination guard exceeded")
            page = self._retry(
                f"okta.list_group_users:{group_name}:page{page_guard}",
                lambda cursor=cursor: self.okta.list_group_users(
                    group_ref=group.id,
                    limit=self.settings.default_page_size,
                    after=cursor,
                ),
            )
            count += sum(1 for user in page.items if user.get("status") == "ACTIVE")
            if not page.next_cursor:
                break
            cursor = page.next_cursor
        return count

    def _upsert_ticket(
        self,
        *,
        run_id: str,
        system_id: str,
        severity: str,
        purchased: int,
        assigned: int,
        remaining: int,
        remaining_percent: Decimal,
    ) -> Ticket:
        self._assert_mutation_lock()
        dedupe_key = f"license-capacity:{system_id}"
        existing = self.freshservice.find_by_dedupe(dedupe_key)
        subject = f"[License][{severity.upper()}] {system_id} 残ライセンス {remaining} ({remaining_percent}%)"
        note = (
            f"Nexus License Capacity Sentinel run={run_id}: purchased={purchased}, "
            f"assigned_active={assigned}, remaining={remaining}, remaining_percent={remaining_percent}%, "
            f"severity={severity}."
        )
        action = "freshservice.ticket.update" if existing else "freshservice.ticket.create"
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="intent",
            action=action,
            target=dedupe_key,
            status="recorded",
            details={"severity": severity, "system_id": system_id},
        )
        try:
            if existing:
                ticket = self._retry(
                    action,
                    lambda: self.freshservice.update_ticket(
                        existing,
                        {
                            "subject": subject,
                            "status": "open",
                            "priority": "urgent" if severity == "shortage" else "high",
                            "custom_fields": {
                                **(existing.custom_fields or {}),
                                "nexus_dedupe_key": dedupe_key,
                                "system_id": system_id,
                                "severity": severity,
                            },
                        },
                    ),
                )
            else:
                ticket = self._retry(
                    action,
                    lambda: self.freshservice.create_ticket(
                        {
                            "subject": subject,
                            "description": "Automated capacity alert generated by Nexus Admin Twin Lab.",
                            "status": "open",
                            "priority": "urgent" if severity == "shortage" else "high",
                            "dedupe_key": dedupe_key,
                            "custom_fields": {
                                "nexus_dedupe_key": dedupe_key,
                                "system_id": system_id,
                                "severity": severity,
                            },
                        }
                    ),
                )
            self._retry(f"freshservice.add_note:{system_id}", lambda: self.freshservice.add_note(ticket, note))
        except ProviderResponseLostError:
            # The side effect may have committed inside the provider boundary. Resolve by
            # business key before deciding whether to retry, preventing a duplicate ticket.
            ticket = self.freshservice.find_by_dedupe(dedupe_key)
            self.retry_log.append(
                {
                    "operation": action,
                    "attempt": 1,
                    "error": "ProviderResponseLostError",
                    "message": "resolved by dedupe lookup after ambiguous response",
                    "retryable": True,
                    "recovered": ticket is not None,
                }
            )
            self.retry_count += 1
            if ticket is None:
                raise
            if not ticket.notes:
                self.freshservice.add_note(ticket, note)
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="result",
            action=action,
            target=str(ticket.id),
            status="succeeded",
            details={"dedupe_key": dedupe_key},
        )
        return ticket

    def _resolve_recovered_ticket(self, *, run_id: str, system_id: str, remaining_percent: Decimal) -> int | None:
        self._assert_mutation_lock()
        dedupe_key = f"license-capacity:{system_id}"
        ticket = self.freshservice.find_by_dedupe(dedupe_key)
        if not ticket or ticket.status == "resolved":
            return ticket.id if ticket else None
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="intent",
            action="freshservice.ticket.resolve",
            target=str(ticket.id),
            status="recorded",
        )
        self._retry(
            f"freshservice.resolve:{system_id}",
            lambda: self.freshservice.update_ticket(ticket, {"status": "resolved", "priority": "low"}),
        )
        self._retry(
            f"freshservice.recovery_note:{system_id}",
            lambda: self.freshservice.add_note(
                ticket,
                f"Capacity recovered in run={run_id}; remaining_percent={remaining_percent}%.",
            ),
        )
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="result",
            action="freshservice.ticket.resolve",
            target=str(ticket.id),
            status="succeeded",
        )
        return ticket.id

    def _data_quality_ticket(self, *, run_id: str, group_name: str, message: str) -> Ticket:
        self._assert_mutation_lock()
        dedupe_key = f"license-ledger-data-quality:{group_name}"
        existing = self.freshservice.find_by_dedupe(dedupe_key)
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="intent",
            action="freshservice.ticket.data_quality",
            target=group_name,
            status="recorded",
            details={"message": message},
        )
        if existing:
            ticket = existing
            self.freshservice.update_ticket(ticket, {"status": "open", "priority": "high"})
        else:
            ticket = self.freshservice.create_ticket(
                {
                    "subject": f"[License][DATA QUALITY] {group_name}",
                    "description": message,
                    "status": "open",
                    "priority": "high",
                    "dedupe_key": dedupe_key,
                    "custom_fields": {"nexus_dedupe_key": dedupe_key, "group_name": group_name},
                }
            )
        self.freshservice.add_note(ticket, f"run={run_id}: {message}")
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="result",
            action="freshservice.ticket.data_quality",
            target=str(ticket.id),
            status="succeeded",
        )
        return ticket

    def run(self, *, triggered_by: str = "manual", scenario_name: str | None = None) -> WorkflowRun:
        if self.settings.workflow_lock_backend == "disabled":
            return self._run_unlocked(triggered_by=triggered_by, scenario_name=scenario_name)

        run_id = f"run-{uuid4()}"
        lock_key = workflow_lock_key(
            environment=self.settings.environment,
            scenario_name=scenario_name,
        )
        owner_token = f"lock-{uuid4()}"
        lock_metadata = {
            "backend": "valkey",
            "lock_key": lock_key,
            "owner_token_sha256": hashlib.sha256(owner_token.encode("utf-8")).hexdigest(),
            "ttl_seconds": self.settings.workflow_lock_ttl_seconds,
        }
        lock = ValkeyWorkflowLock(
            self.settings.valkey_url,
            key=lock_key,
            owner_token=owner_token,
            ttl_seconds=self.settings.workflow_lock_ttl_seconds,
            heartbeat_seconds=self.settings.workflow_lock_heartbeat_seconds,
            client=self.lock_client,
        )
        try:
            lease = lock.acquire()
        except WorkflowLockBusy as exc:
            return self._lock_decision_run(
                run_id=run_id,
                scenario_name=scenario_name,
                triggered_by=triggered_by,
                status="another_execution_in_progress",
                lock_metadata=lock_metadata,
                error=str(exc),
            )
        except WorkflowLockUnavailable as exc:
            return self._lock_decision_run(
                run_id=run_id,
                scenario_name=scenario_name,
                triggered_by=triggered_by,
                status="failed_lock_unavailable",
                lock_metadata=lock_metadata,
                error=str(exc),
            )

        with lease:
            self.lock_lease = lease
            try:
                existing = self.session.scalar(
                    select(IdempotencyRecord).where(
                        IdempotencyRecord.scope == WORKFLOW_NAME,
                        IdempotencyRecord.key == lock_key,
                    )
                )
                if existing is not None:
                    return self._lock_decision_run(
                        run_id=run_id,
                        scenario_name=scenario_name,
                        triggered_by=triggered_by,
                        status="already_executed",
                        lock_metadata=lock_metadata,
                        error=None,
                        result_ref=existing.result_ref,
                    )

                idempotency = IdempotencyRecord(
                    scope=WORKFLOW_NAME,
                    key=lock_key,
                    result_ref=run_id,
                )
                self.session.add(idempotency)
                run = self._run_unlocked(
                    triggered_by=triggered_by,
                    scenario_name=scenario_name,
                    run_id=run_id,
                    lock_metadata=lock_metadata,
                )
                self.session.commit()
                return run
            finally:
                self.lock_lease = None

    def _lock_decision_run(
        self,
        *,
        run_id: str,
        scenario_name: str | None,
        triggered_by: str,
        status: str,
        lock_metadata: dict[str, Any],
        error: str | None,
        result_ref: str | None = None,
    ) -> WorkflowRun:
        now = datetime.now(timezone.utc)
        result = {
            "summary": {"executed": False, "reason": status},
            "lock": lock_metadata,
            "result_ref": result_ref,
        }
        print(
            __import__("json").dumps(
                {
                    "event": "workflow_lock_decision",
                    "correlation_id": run_id,
                    "status": status,
                    "error": error,
                    **lock_metadata,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        run = WorkflowRun(
            id=run_id,
            workflow=WORKFLOW_NAME,
            scenario_name=scenario_name,
            status=status,
            triggered_by=triggered_by,
            result=result,
            error=error,
            started_at=now,
            completed_at=now,
        )
        self.session.add(run)
        AuditService.record(
            self.session,
            run_id=run_id,
            phase="result",
            action="workflow.lock.decision",
            target=lock_metadata.get("lock_key"),
            status=status,
            details={
                **lock_metadata,
                "executed": False,
                "reason": status,
                "result_ref": result_ref,
                "error": error,
            },
        )
        return run

    def _run_unlocked(
        self,
        *,
        triggered_by: str = "manual",
        scenario_name: str | None = None,
        run_id: str | None = None,
        lock_metadata: dict[str, Any] | None = None,
    ) -> WorkflowRun:
        run = WorkflowRun(
            id=run_id or f"run-{uuid4()}",
            workflow=WORKFLOW_NAME,
            scenario_name=scenario_name,
            status="running",
            triggered_by=triggered_by,
        )
        self.session.add(run)
        self.session.flush()
        AuditService.record(
            self.session,
            run_id=run.id,
            phase="intent",
            action="workflow.license_capacity_sentinel",
            target="all-application-groups",
            status="recorded",
        )
        system_results: list[dict[str, Any]] = []
        data_quality: list[dict[str, Any]] = []
        try:
            entitlements = self.session.scalars(
                select(LicenseEntitlement)
                .where(LicenseEntitlement.active.is_(True))
                .order_by(LicenseEntitlement.system_id)
            ).all()
            entitlement_by_group = {row.okta_group: row for row in entitlements}
            app_groups = self.session.scalars(
                select(Group).where(Group.type == "application_assignment").order_by(Group.name)
            ).all()
            for group in app_groups:
                if group.name not in entitlement_by_group:
                    message = "Okta application group exists but no active license ledger row was found. Capacity was not calculated."
                    ticket = self._data_quality_ticket(run_id=run.id, group_name=group.name, message=message)
                    data_quality.append({"group": group.name, "message": message, "ticket_id": ticket.id})

            for entitlement in entitlements:
                group = self.okta.get_group(entitlement.okta_group)
                if not group:
                    message = "License ledger row exists but the mapped Okta group was not found. Capacity was not calculated."
                    ticket = self._data_quality_ticket(
                        run_id=run.id, group_name=entitlement.okta_group, message=message
                    )
                    data_quality.append(
                        {"group": entitlement.okta_group, "message": message, "ticket_id": ticket.id}
                    )
                    continue
                assigned = self._active_group_member_count(entitlement.okta_group)
                remaining, remaining_percent, severity = calculate_capacity_severity(
                    purchased=entitlement.purchased_quantity,
                    assigned=assigned,
                    critical_threshold_percent=entitlement.critical_threshold_percent,
                )
                snapshot = LicenseSnapshot(
                    id=f"lss-{uuid4()}",
                    run_id=run.id,
                    system_id=entitlement.system_id,
                    okta_group=entitlement.okta_group,
                    purchased=entitlement.purchased_quantity,
                    assigned_active=assigned,
                    remaining=remaining,
                    remaining_percent=float(remaining_percent),
                    severity=severity,
                    ledger_hash=entitlement.source_hash,
                )
                self.session.add(snapshot)
                ticket_id: int | None
                if severity in {"critical", "shortage"}:
                    ticket = self._upsert_ticket(
                        run_id=run.id,
                        system_id=entitlement.system_id,
                        severity=severity,
                        purchased=entitlement.purchased_quantity,
                        assigned=assigned,
                        remaining=remaining,
                        remaining_percent=remaining_percent,
                    )
                    ticket_id = ticket.id
                else:
                    ticket_id = self._resolve_recovered_ticket(
                        run_id=run.id,
                        system_id=entitlement.system_id,
                        remaining_percent=remaining_percent,
                    )
                system_results.append(
                    {
                        "system_id": entitlement.system_id,
                        "okta_group": entitlement.okta_group,
                        "purchased": entitlement.purchased_quantity,
                        "assigned_active": assigned,
                        "remaining": remaining,
                        "remaining_percent": float(remaining_percent),
                        "severity": severity,
                        "ticket_id": ticket_id,
                    }
                )
            run.status = "completed_with_errors" if data_quality else "succeeded"
            run.result = {
                "systems": system_results,
                "data_quality": data_quality,
                "retry_log": self.retry_log,
                "summary": {
                    "system_count": len(system_results),
                    "critical_count": sum(1 for row in system_results if row["severity"] == "critical"),
                    "shortage_count": sum(1 for row in system_results if row["severity"] == "shortage"),
                    "data_quality_count": len(data_quality),
                },
                "lock": lock_metadata,
            }
            run.retry_count = self.retry_count
            run.completed_at = datetime.now(timezone.utc)
            AuditService.record(
                self.session,
                run_id=run.id,
                phase="result",
                action="workflow.license_capacity_sentinel",
                target="all-application-groups",
                status=run.status,
                details=run.result["summary"],
            )
            EventService.emit(
                self.session,
                subject="nexus.twin.license.capacity.completed.v1",
                payload={"run_id": run.id, "status": run.status, "summary": run.result["summary"]},
                correlation_id=run.id,
            )
            self.session.flush()
            run_dir = self.evidence.write_license_run(self.session, run)
            run.evidence_path = str(run_dir)
            self.session.flush()
            return run
        except Exception as exc:
            if isinstance(exc, WorkflowLockError):
                self.session.rollback()
                return self._lock_decision_run(
                    run_id=run.id,
                    scenario_name=scenario_name,
                    triggered_by=triggered_by,
                    status="failed_lock_unavailable",
                    lock_metadata=lock_metadata or {"backend": "valkey"},
                    error=f"{type(exc).__name__}: {exc}",
                )
            run.status = "failed"
            run.error = f"{type(exc).__name__}: {exc}"
            run.retry_count = self.retry_count
            run.result = {
                "systems": system_results,
                "data_quality": data_quality,
                "retry_log": self.retry_log,
                "summary": {"system_count": len(system_results), "failure": run.error},
                "lock": lock_metadata,
            }
            run.completed_at = datetime.now(timezone.utc)
            AuditService.record(
                self.session,
                run_id=run.id,
                phase="result",
                action="workflow.license_capacity_sentinel",
                target="all-application-groups",
                status="failed",
                details={"error": run.error},
            )
            self.session.flush()
            run_dir = self.evidence.write_license_run(self.session, run)
            run.evidence_path = str(run_dir)
            self.session.flush()
            return run

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
import redis
from sqlalchemy import func, select

from nexus_admin_twin_lab.models import (
    AuditEntry,
    IdempotencyRecord,
    LicenseSnapshot,
    Ticket,
    WorkflowRun,
)
from nexus_admin_twin_lab.scenario import ScenarioService
from nexus_admin_twin_lab.workflow import LicenseCapacitySentinel, public_workflow_error
from nexus_admin_twin_lab.workflow_lock import (
    ValkeyWorkflowLock,
    WorkflowLockBusy,
    WorkflowLockUnavailable,
    workflow_lock_key,
)


class FakeValkey:
    def __init__(self, *, unavailable: bool = False) -> None:
        self.unavailable = unavailable
        self._values: dict[str, tuple[str, float]] = {}
        self._mutex = threading.Lock()

    def _check(self) -> None:
        if self.unavailable:
            raise redis.exceptions.ConnectionError("synthetic Valkey outage")

    def _expire(self, key: str) -> None:
        value = self._values.get(key)
        if value is not None and value[1] <= time.monotonic():
            self._values.pop(key, None)

    def set(self, key, value, *, nx, px):
        self._check()
        with self._mutex:
            self._expire(key)
            if nx and key in self._values:
                return False
            self._values[key] = (value, time.monotonic() + px / 1000)
            return True

    def get(self, key):
        self._check()
        with self._mutex:
            self._expire(key)
            value = self._values.get(key)
            return value[0] if value else None

    def eval(self, script, number_of_keys, key, *args):
        del number_of_keys
        self._check()
        with self._mutex:
            self._expire(key)
            current = self._values.get(key)
            owner = args[0]
            if current is None or current[0] != owner:
                return 0
            if "pexpire" in script:
                self._values[key] = (owner, time.monotonic() + int(args[1]) / 1000)
            else:
                self._values.pop(key, None)
            return 1


def _lock(client, *, owner: str, ttl: float = 1.0) -> ValkeyWorkflowLock:
    return ValkeyWorkflowLock(
        "redis://unused",
        key="nexus:test:lock",
        owner_token=owner,
        ttl_seconds=ttl,
        heartbeat_seconds=0,
        client=client,
    )


def test_twenty_parallel_acquisitions_have_one_owner() -> None:
    client = FakeValkey()
    barrier = threading.Barrier(20)
    release = threading.Event()

    def contender(index: int) -> bool:
        barrier.wait()
        try:
            lease = _lock(client, owner=f"owner-{index}").acquire()
        except WorkflowLockBusy:
            return False
        release.wait(timeout=2)
        lease.release()
        return True

    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(contender, index) for index in range(20)]
        time.sleep(0.1)
        release.set()
        outcomes = [future.result() for future in futures]

    assert outcomes.count(True) == 1
    assert outcomes.count(False) == 19


def test_ttl_recovers_abandoned_lock(capsys) -> None:
    client = FakeValkey()
    _lock(client, owner="dead-owner", ttl=0.05).acquire()
    with pytest.raises(WorkflowLockBusy):
        _lock(client, owner="next-owner", ttl=0.05).acquire()

    time.sleep(0.06)
    lease = _lock(client, owner="next-owner", ttl=0.05).acquire()
    assert lease.release() is True
    lock_logs = capsys.readouterr().out
    assert "dead-owner" not in lock_logs
    assert "next-owner" not in lock_logs
    assert "owner_token_sha256" in lock_logs


def test_heartbeat_extends_owned_lock() -> None:
    client = FakeValkey()
    lease = ValkeyWorkflowLock(
        "redis://unused",
        key="nexus:test:lock",
        owner_token="heartbeat-owner",
        ttl_seconds=0.05,
        heartbeat_seconds=0.01,
        client=client,
    ).acquire()
    lease.start_heartbeat()

    time.sleep(0.09)
    lease.assert_owned()
    assert lease.release() is True


def test_other_owner_cannot_release_lock() -> None:
    client = FakeValkey()
    lease = _lock(client, owner="owner-a").acquire()
    assert client.set("nexus:test:lock", "owner-b", nx=False, px=1000) is True

    assert lease.release() is False
    assert client.get("nexus:test:lock") == "owner-b"


def test_valkey_outage_fails_closed_at_acquire() -> None:
    with pytest.raises(WorkflowLockUnavailable, match="synthetic Valkey outage"):
        _lock(FakeValkey(unavailable=True), owner="owner-a").acquire()


def test_lock_key_scopes_environment_scenario_and_week() -> None:
    from datetime import datetime, timezone

    key = workflow_lock_key(
        environment="compose/test",
        scenario_name="license-critical",
        now=datetime(2026, 8, 2, tzinfo=timezone.utc),
    )
    assert key.endswith("compose_test:license-critical:2026-W31")


def _workflow_settings(settings):
    return settings.model_copy(
        update={
            "workflow_lock_backend": "valkey",
            "workflow_lock_ttl_seconds": 30.0,
            "workflow_lock_heartbeat_seconds": 0.0,
        }
    )


def _mutation_counts(session) -> tuple[int, int, int]:
    return (
        session.scalar(select(func.count()).select_from(Ticket)) or 0,
        session.scalar(select(func.count()).select_from(LicenseSnapshot)) or 0,
        session.scalar(select(func.count()).select_from(IdempotencyRecord)) or 0,
    )


def _assert_persisted_decision(
    app,
    *,
    run_id: str,
    status: str,
    lock_key: str,
    result_ref: str | None,
    error_contains: str | None = None,
) -> None:
    with app.state.db.session() as session:
        run = session.get(WorkflowRun, run_id)
        assert run is not None
        assert run.status == status
        assert run.result["summary"] == {"executed": False, "reason": status}
        assert run.result["result_ref"] == result_ref
        assert run.evidence_path is None

        audit = session.scalar(
            select(AuditEntry).where(
                AuditEntry.run_id == run_id,
                AuditEntry.action == "workflow.lock.decision",
            )
        )
        assert audit is not None
        assert audit.phase == "result"
        assert audit.target == lock_key
        assert audit.status == status
        assert audit.details["executed"] is False
        assert audit.details["reason"] == status
        assert audit.details["result_ref"] == result_ref
        assert "owner_token" not in run.result["lock"]
        assert "owner_token" not in audit.details
        owner_fingerprint = run.result["lock"]["owner_token_sha256"]
        assert len(owner_fingerprint) == 64
        int(owner_fingerprint, 16)
        assert audit.details["owner_token_sha256"] == owner_fingerprint
        if error_contains is None:
            assert run.error is None
            assert audit.details["error"] is None
        else:
            assert error_contains in (run.error or "")
            assert error_contains in (audit.details["error"] or "")


def test_valkey_workflow_success_then_already_executed_is_persisted(app, client, settings) -> None:
    workflow_settings = _workflow_settings(settings)
    lock_client = FakeValkey()
    scenario_name = "license-critical"
    lock_key = workflow_lock_key(
        environment=workflow_settings.environment,
        scenario_name=scenario_name,
    )

    with app.state.db.session() as session:
        ScenarioService(workflow_settings.scenario_dir).activate(
            session, scenario_name, force=True
        )
        first = LicenseCapacitySentinel(
            session, workflow_settings, lock_client=lock_client
        ).run(triggered_by="pytest-valkey", scenario_name=scenario_name)
        counts_after_first = _mutation_counts(session)
        second = LicenseCapacitySentinel(
            session, workflow_settings, lock_client=lock_client
        ).run(triggered_by="pytest-valkey", scenario_name=scenario_name)
        counts_after_second = _mutation_counts(session)

        assert first.status == "succeeded"
        assert second.status == "already_executed"
        assert second.result["result_ref"] == first.id
        assert counts_after_first == counts_after_second
        assert counts_after_second[0] == 1
        assert counts_after_second[2] == 1
        first_id = first.id
        second_id = second.id
        first_systems = first.result["systems"]

    _assert_persisted_decision(
        app,
        run_id=second_id,
        status="already_executed",
        lock_key=lock_key,
        result_ref=first_id,
    )

    state_run = next(item for item in client.get("/lab/state").json()["runs"] if item["id"] == second_id)
    assert state_run["result"]["effective_result"]["systems"] == first_systems
    assert "lock" not in state_run["result"]
    assert "retry_log" not in state_run["result"]

    runs = client.get("/workflows/license-capacity-sentinel/runs").json()["runs"]
    api_run = next(item for item in runs if item["run_id"] == second_id)
    assert api_run["result"]["effective_result"]["systems"] == first_systems
    assert "lock" not in api_run["result"]
    assert "retry_log" not in api_run["result"]


def test_valkey_workflow_busy_decision_is_persisted_without_mutation(app, settings) -> None:
    workflow_settings = _workflow_settings(settings)
    client = FakeValkey()
    scenario_name = "license-critical"
    lock_key = workflow_lock_key(
        environment=workflow_settings.environment,
        scenario_name=scenario_name,
    )
    held_lease = ValkeyWorkflowLock(
        workflow_settings.valkey_url,
        key=lock_key,
        owner_token="existing-owner",
        ttl_seconds=workflow_settings.workflow_lock_ttl_seconds,
        heartbeat_seconds=0,
        client=client,
    ).acquire()

    try:
        with app.state.db.session() as session:
            ScenarioService(workflow_settings.scenario_dir).activate(
                session, scenario_name, force=True
            )
            before = _mutation_counts(session)
            decision = LicenseCapacitySentinel(
                session, workflow_settings, lock_client=client
            ).run(triggered_by="pytest-valkey", scenario_name=scenario_name)
            after = _mutation_counts(session)

            assert decision.status == "another_execution_in_progress"
            assert public_workflow_error(decision) == "workflow_lock_busy"
            assert after == before
            decision_id = decision.id
    finally:
        held_lease.release()

    _assert_persisted_decision(
        app,
        run_id=decision_id,
        status="another_execution_in_progress",
        lock_key=lock_key,
        result_ref=None,
        error_contains="another workflow owns lock",
    )


def test_valkey_workflow_unavailable_decision_is_persisted_without_mutation(
    app, settings
) -> None:
    workflow_settings = _workflow_settings(settings)
    scenario_name = "license-critical"
    lock_key = workflow_lock_key(
        environment=workflow_settings.environment,
        scenario_name=scenario_name,
    )

    with app.state.db.session() as session:
        ScenarioService(workflow_settings.scenario_dir).activate(
            session, scenario_name, force=True
        )
        before = _mutation_counts(session)
        decision = LicenseCapacitySentinel(
            session,
            workflow_settings,
            lock_client=FakeValkey(unavailable=True),
        ).run(triggered_by="pytest-valkey", scenario_name=scenario_name)
        after = _mutation_counts(session)

        assert decision.status == "failed_lock_unavailable"
        assert public_workflow_error(decision) == "workflow_lock_unavailable"
        assert after == before
        decision_id = decision.id

    _assert_persisted_decision(
        app,
        run_id=decision_id,
        status="failed_lock_unavailable",
        lock_key=lock_key,
        result_ref=None,
        error_contains="synthetic Valkey outage",
    )

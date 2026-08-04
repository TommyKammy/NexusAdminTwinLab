from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
import redis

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


def test_ttl_recovers_abandoned_lock() -> None:
    client = FakeValkey()
    _lock(client, owner="dead-owner", ttl=0.05).acquire()
    with pytest.raises(WorkflowLockBusy):
        _lock(client, owner="next-owner", ttl=0.05).acquire()

    time.sleep(0.06)
    lease = _lock(client, owner="next-owner", ttl=0.05).acquire()
    assert lease.release() is True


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

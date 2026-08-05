from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import redis


RELEASE_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('del', KEYS[1])
end
return 0
"""

RENEW_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('pexpire', KEYS[1], ARGV[2])
end
return 0
"""


def _owner_token_sha256(owner_token: str) -> str:
    return hashlib.sha256(owner_token.encode("utf-8")).hexdigest()


class WorkflowLockError(RuntimeError):
    pass


class WorkflowLockBusy(WorkflowLockError):
    pass


class WorkflowLockUnavailable(WorkflowLockError):
    pass


class WorkflowLockLost(WorkflowLockError):
    pass


@dataclass
class LockLease:
    client: Any
    key: str
    owner_token: str
    ttl_seconds: float
    heartbeat_seconds: float
    _stop: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _lost: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _thread: threading.Thread | None = field(default=None, init=False, repr=False)

    @property
    def ttl_ms(self) -> int:
        return max(1, int(self.ttl_seconds * 1000))

    def start_heartbeat(self) -> None:
        if self.heartbeat_seconds <= 0:
            return
        self._thread = threading.Thread(
            target=self._heartbeat_loop,
            name=f"workflow-lock-{_owner_token_sha256(self.owner_token)[:8]}",
            daemon=True,
        )
        self._thread.start()

    def _heartbeat_loop(self) -> None:
        while not self._stop.wait(self.heartbeat_seconds):
            try:
                if not self.renew():
                    self._lost.set()
                    return
            except WorkflowLockUnavailable:
                self._lost.set()
                return

    def renew(self) -> bool:
        try:
            return bool(
                self.client.eval(
                    RENEW_SCRIPT,
                    1,
                    self.key,
                    self.owner_token,
                    self.ttl_ms,
                )
            )
        except redis.exceptions.RedisError as exc:
            raise WorkflowLockUnavailable(f"Valkey renew failed: {exc}") from exc

    def assert_owned(self) -> None:
        if self._lost.is_set():
            raise WorkflowLockLost(f"workflow lock was lost: {self.key}")
        try:
            owner = self.client.get(self.key)
        except redis.exceptions.RedisError as exc:
            raise WorkflowLockUnavailable(f"Valkey ownership check failed: {exc}") from exc
        if owner != self.owner_token:
            self._lost.set()
            raise WorkflowLockLost(
                f"workflow lock owner mismatch ({_owner_token_sha256(self.owner_token)[:8]}): {self.key}"
            )

    def release(self) -> bool:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=max(0.1, self.heartbeat_seconds * 2))
        try:
            return bool(self.client.eval(RELEASE_SCRIPT, 1, self.key, self.owner_token))
        except redis.exceptions.RedisError as exc:
            raise WorkflowLockUnavailable(f"Valkey release failed: {exc}") from exc

    def __enter__(self) -> LockLease:
        self.start_heartbeat()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        try:
            released = self.release()
            _log(
                "workflow_lock_released",
                lock_key=self.key,
                owner_token_sha256=_owner_token_sha256(self.owner_token),
                released=released,
            )
        except WorkflowLockUnavailable as release_error:
            _log(
                "workflow_lock_release_error",
                lock_key=self.key,
                owner_token_sha256=_owner_token_sha256(self.owner_token),
                error=str(release_error),
            )


class ValkeyWorkflowLock:
    def __init__(
        self,
        url: str,
        *,
        key: str,
        ttl_seconds: float,
        heartbeat_seconds: float,
        owner_token: str | None = None,
        client: Any | None = None,
    ) -> None:
        self.key = key
        self.owner_token = owner_token or f"owner-{uuid4()}"
        self.ttl_seconds = ttl_seconds
        self.heartbeat_seconds = heartbeat_seconds
        self.client = client or redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=1.0,
            socket_timeout=1.0,
        )

    def acquire(self) -> LockLease:
        ttl_ms = max(1, int(self.ttl_seconds * 1000))
        try:
            acquired = self.client.set(self.key, self.owner_token, nx=True, px=ttl_ms)
        except redis.exceptions.RedisError as exc:
            raise WorkflowLockUnavailable(f"Valkey lock acquisition failed: {exc}") from exc
        if not acquired:
            raise WorkflowLockBusy(f"another workflow owns lock: {self.key}")
        _log(
            "workflow_lock_acquired",
            lock_key=self.key,
            owner_token_sha256=_owner_token_sha256(self.owner_token),
            ttl_ms=ttl_ms,
        )
        return LockLease(
            client=self.client,
            key=self.key,
            owner_token=self.owner_token,
            ttl_seconds=self.ttl_seconds,
            heartbeat_seconds=self.heartbeat_seconds,
        )


def workflow_lock_key(*, environment: str, scenario_name: str | None, now: datetime | None = None) -> str:
    current = now or datetime.now(timezone.utc)
    iso_year, iso_week, _ = current.isocalendar()
    environment_part = _key_part(environment)
    scenario_part = _key_part(scenario_name or "none")
    return (
        "nexus:workflow-lock:license-capacity-sentinel:"
        f"{environment_part}:{scenario_part}:{iso_year}-W{iso_week:02d}"
    )


def _key_part(value: str) -> str:
    return "".join(character if character.isalnum() or character in "-_" else "_" for character in value)


def _log(event: str, **fields: Any) -> None:
    print(json.dumps({"event": event, **fields}, ensure_ascii=False), flush=True)

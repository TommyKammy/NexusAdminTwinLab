from __future__ import annotations

import asyncio
import inspect
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

import nats
from nats.js.errors import NotFoundError
from sqlalchemy import select

from .db import Database
from .models import OutboxEvent, utcnow

DEFAULT_DUPLICATE_WINDOW_SECONDS = 86_400.0


@dataclass(frozen=True)
class PublishResult:
    event_id: str
    subject: str
    stream: str
    sequence: int
    published_at: str


class OutboxPublisher:
    """Publish the PostgreSQL outbox to JetStream with ACK-before-commit semantics."""

    def __init__(
        self,
        database: Database,
        *,
        stream_name: str = "NEXUS_ADMIN_EVENTS",
        subject_pattern: str = "nexus.twin.>",
        duplicate_window_seconds: float = DEFAULT_DUPLICATE_WINDOW_SECONDS,
        after_ack: Callable[[OutboxEvent, Any], Any] | None = None,
    ) -> None:
        self.database = database
        self.stream_name = stream_name
        self.subject_pattern = subject_pattern
        self.duplicate_window_seconds = duplicate_window_seconds
        self.after_ack = after_ack

    async def ensure_stream(self, jetstream: Any) -> None:
        try:
            info = await jetstream.stream_info(self.stream_name)
        except NotFoundError:
            await jetstream.add_stream(
                name=self.stream_name,
                subjects=[self.subject_pattern],
                duplicate_window=self.duplicate_window_seconds,
            )
            return

        subjects = set(info.config.subjects or [])
        changed = False
        if self.subject_pattern not in subjects:
            subjects.add(self.subject_pattern)
            info.config.subjects = sorted(subjects)
            changed = True
        if info.config.duplicate_window != self.duplicate_window_seconds:
            info.config.duplicate_window = self.duplicate_window_seconds
            changed = True
        if changed:
            await jetstream.update_stream(config=info.config)

    async def publish_one(self, jetstream: Any) -> PublishResult | None:
        with self.database.session() as session:
            event = session.scalar(
                select(OutboxEvent)
                .where(OutboxEvent.published.is_(False))
                .order_by(OutboxEvent.created_at, OutboxEvent.id)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if event is None:
                return None

            envelope = {
                "id": event.id,
                "subject": event.subject,
                "payload": event.payload,
                "correlation_id": event.correlation_id,
                "created_at": _isoformat(event.created_at),
            }
            ack = await jetstream.publish(
                event.subject,
                json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode(),
                stream=self.stream_name,
                headers={"Nats-Msg-Id": event.id},
            )

            if self.after_ack is not None:
                outcome = self.after_ack(event, ack)
                if inspect.isawaitable(outcome):
                    await outcome

            published_at = utcnow()
            event.published = True
            event.published_at = published_at
            return PublishResult(
                event_id=event.id,
                subject=event.subject,
                stream=ack.stream,
                sequence=ack.seq,
                published_at=published_at.isoformat(),
            )

    async def publish_until_idle(self, jetstream: Any, *, limit: int = 1000) -> list[PublishResult]:
        results: list[PublishResult] = []
        while len(results) < limit:
            result = await self.publish_one(jetstream)
            if result is None:
                break
            results.append(result)
        return results


async def run_publisher(
    database: Database,
    nats_url: str,
    *,
    once: bool = False,
    idle_seconds: float = 0.5,
    reconnect_seconds: float = 1.0,
) -> int:
    publisher = OutboxPublisher(database)
    published_count = 0

    async def error_cb(exc: Exception) -> None:
        _log("nats_error", error_type=type(exc).__name__, error=str(exc))

    async def disconnected_cb() -> None:
        _log("nats_disconnected")

    async def reconnected_cb() -> None:
        _log("nats_reconnected")

    while True:
        connection = None
        try:
            connection = await nats.connect(
                nats_url,
                name="nexus-admin-twin-lab-outbox-publisher",
                connect_timeout=2,
                allow_reconnect=True,
                max_reconnect_attempts=-1,
                error_cb=error_cb,
                disconnected_cb=disconnected_cb,
                reconnected_cb=reconnected_cb,
            )
            jetstream = connection.jetstream()
            await publisher.ensure_stream(jetstream)

            while True:
                result = await publisher.publish_one(jetstream)
                if result is None:
                    if once:
                        _log("publisher_idle", published_count=published_count)
                        return published_count
                    await asyncio.sleep(idle_seconds)
                    continue
                published_count += 1
                _log("outbox_published", **asdict(result), published_count=published_count)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            _log("publisher_error", error_type=type(exc).__name__, error=str(exc))
            if once:
                raise
            await asyncio.sleep(reconnect_seconds)
        finally:
            if connection is not None and not connection.is_closed:
                await connection.close()


def _isoformat(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _log(event: str, **fields: Any) -> None:
    print(json.dumps({"event": event, **fields}, ensure_ascii=False), flush=True)

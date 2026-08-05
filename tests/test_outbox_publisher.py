from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from nexus_admin_twin_lab.db import Database
from nexus_admin_twin_lab.events import EventService
from nexus_admin_twin_lab.models import OutboxEvent
from nexus_admin_twin_lab.outbox_publisher import DEFAULT_DUPLICATE_WINDOW_SECONDS, OutboxPublisher


@dataclass
class FakeAck:
    stream: str = "NEXUS_ADMIN_EVENTS"
    seq: int = 1


class FakeJetStream:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[str, bytes, str, dict[str, str]]] = []
        self.unique_message_ids: set[str] = set()
        self.stream_config = SimpleNamespace(subjects=[], duplicate_window=120.0)
        self.stream_updates = 0

    async def stream_info(self, stream_name):
        assert stream_name == "NEXUS_ADMIN_EVENTS"
        return SimpleNamespace(config=self.stream_config)

    async def update_stream(self, *, config):
        assert config is self.stream_config
        self.stream_updates += 1

    async def publish(self, subject, payload, *, stream, headers):
        self.calls.append((subject, payload, stream, headers))
        if self.fail:
            raise ConnectionError("synthetic NATS outage")
        self.unique_message_ids.add(headers["Nats-Msg-Id"])
        return FakeAck(seq=len(self.unique_message_ids))


def _database(tmp_path) -> Database:
    db = Database(f"sqlite:///{tmp_path / 'publisher.db'}")
    db.create_all()
    return db


def _emit(db: Database) -> str:
    with db.session() as session:
        event = EventService.emit(
            session,
            subject="nexus.twin.license.capacity.completed.v1",
            payload={"status": "completed"},
            correlation_id="corr-1",
        )
        return event.id


def _reload(db: Database, event_id: str) -> OutboxEvent:
    with db.session() as session:
        return session.scalar(select(OutboxEvent).where(OutboxEvent.id == event_id))


def test_marks_published_only_after_jetstream_ack(tmp_path) -> None:
    db = _database(tmp_path)
    event_id = _emit(db)
    jetstream = FakeJetStream()
    observed = {}

    def after_ack(event, ack) -> None:
        observed["published_at_ack"] = event.published
        observed["stream"] = ack.stream

    publisher = OutboxPublisher(db, after_ack=after_ack)
    asyncio.run(publisher.ensure_stream(jetstream))
    result = asyncio.run(publisher.publish_one(jetstream))

    assert result is not None
    assert jetstream.stream_config.subjects == ["nexus.twin.>"]
    assert jetstream.stream_config.duplicate_window == DEFAULT_DUPLICATE_WINDOW_SECONDS
    assert jetstream.stream_updates == 1
    assert observed == {"published_at_ack": False, "stream": "NEXUS_ADMIN_EVENTS"}
    stored = _reload(db, event_id)
    assert stored.published is True
    assert stored.published_at is not None
    subject, payload, stream, headers = jetstream.calls[0]
    assert subject == stored.subject
    assert stream == "NEXUS_ADMIN_EVENTS"
    assert headers == {"Nats-Msg-Id": event_id}
    assert json.loads(payload)["id"] == event_id


def test_nats_failure_preserves_unpublished_row(tmp_path) -> None:
    db = _database(tmp_path)
    event_id = _emit(db)

    with pytest.raises(ConnectionError, match="synthetic NATS outage"):
        asyncio.run(OutboxPublisher(db).publish_one(FakeJetStream(fail=True)))

    stored = _reload(db, event_id)
    assert stored.published is False
    assert stored.published_at is None


def test_crash_after_ack_retries_same_message_id_without_duplicate(tmp_path) -> None:
    db = _database(tmp_path)
    event_id = _emit(db)
    jetstream = FakeJetStream()

    def crash_after_ack(event, ack) -> None:
        del event, ack
        raise RuntimeError("synthetic process death after ACK")

    with pytest.raises(RuntimeError, match="after ACK"):
        asyncio.run(OutboxPublisher(db, after_ack=crash_after_ack).publish_one(jetstream))

    assert _reload(db, event_id).published is False
    result = asyncio.run(OutboxPublisher(db).publish_one(jetstream))

    assert result is not None
    assert _reload(db, event_id).published is True
    assert [call[3]["Nats-Msg-Id"] for call in jetstream.calls] == [event_id, event_id]
    assert jetstream.unique_message_ids == {event_id}

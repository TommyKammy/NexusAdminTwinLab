from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from .models import OutboxEvent


class EventService:
    @staticmethod
    def emit(
        session: Session,
        *,
        subject: str,
        payload: dict[str, Any],
        correlation_id: str | None = None,
    ) -> OutboxEvent:
        event = OutboxEvent(
            id=f"evt-{uuid4()}",
            subject=subject,
            payload=payload,
            correlation_id=correlation_id,
        )
        session.add(event)
        session.flush()
        return event

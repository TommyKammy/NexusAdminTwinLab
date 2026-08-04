from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from .models import AuditEntry


class AuditService:
    @staticmethod
    def record(
        session: Session,
        *,
        run_id: str | None,
        phase: str,
        action: str,
        target: str | None,
        status: str,
        details: dict[str, Any] | None = None,
    ) -> AuditEntry:
        entry = AuditEntry(
            id=f"aud-{uuid4()}",
            run_id=run_id,
            phase=phase,
            action=action,
            target=target,
            status=status,
            details=details or {},
        )
        session.add(entry)
        session.flush()
        return entry

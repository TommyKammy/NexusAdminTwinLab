from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from .models import FaultRule


class ProviderError(RuntimeError):
    retryable: bool = False


class ProviderHTTPError(ProviderError):
    def __init__(self, status_code: int, message: str, retry_after_seconds: float | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds
        self.retryable = status_code in {408, 409, 425, 429, 500, 502, 503, 504}


class ProviderTimeoutError(ProviderError):
    retryable = True


class ProviderResponseLostError(ProviderError):
    retryable = True


class ProviderInvalidJSONError(ProviderError):
    retryable = False


@dataclass(slots=True)
class FaultMatch:
    id: str
    effect: str
    status_code: int | None
    retry_after_seconds: float | None
    delay_ms: int
    metadata: dict[str, Any]


class FaultService:
    @staticmethod
    def create(session: Session, data: dict[str, Any]) -> FaultRule:
        rule = FaultRule(
            id=f"flt-{uuid4()}",
            provider=data["provider"],
            operation=data["operation"],
            effect=data["effect"],
            phase=data.get("phase", "before"),
            status_code=data.get("status_code"),
            retry_after_seconds=data.get("retry_after_seconds"),
            delay_ms=data.get("delay_ms", 0),
            page_number=data.get("page_number"),
            remaining_triggers=data.get("remaining_triggers", 1),
            active=True,
            metadata_json=data.get("metadata", {}),
        )
        session.add(rule)
        session.flush()
        return rule

    @staticmethod
    def consume(
        session: Session,
        *,
        provider: str,
        operation: str,
        phase: str = "before",
        page_number: int | None = None,
    ) -> FaultMatch | None:
        stmt = (
            select(FaultRule)
            .where(
                FaultRule.active.is_(True),
                FaultRule.provider == provider,
                FaultRule.operation == operation,
                FaultRule.phase == phase,
                or_(FaultRule.page_number.is_(None), FaultRule.page_number == page_number),
            )
            .order_by(FaultRule.created_at, FaultRule.id)
            .limit(1)
        )
        rule = session.scalar(stmt)
        if not rule:
            return None
        rule.remaining_triggers -= 1
        if rule.remaining_triggers <= 0:
            rule.active = False
        session.flush()
        return FaultMatch(
            id=rule.id,
            effect=rule.effect,
            status_code=rule.status_code,
            retry_after_seconds=rule.retry_after_seconds,
            delay_ms=rule.delay_ms,
            metadata=rule.metadata_json or {},
        )

    @staticmethod
    def apply(match: FaultMatch | None) -> None:
        if not match:
            return
        if match.delay_ms:
            time.sleep(match.delay_ms / 1000)
        if match.effect == "delay":
            return
        if match.effect == "http_error":
            status = match.status_code or 503
            raise ProviderHTTPError(status, f"injected provider HTTP {status}", match.retry_after_seconds)
        if match.effect == "timeout":
            raise ProviderTimeoutError("injected provider timeout")
        if match.effect == "response_lost":
            raise ProviderResponseLostError("injected response lost after side effect")
        if match.effect == "invalid_json":
            raise ProviderInvalidJSONError("injected invalid JSON response")
        raise RuntimeError(f"unsupported fault effect: {match.effect}")

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AutomationWorkflow, EventHook, WebhookDelivery, WebhookReceiver


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_okta_event_hook_payload(
    *, hook: EventHook, event_type: str, event_id: str, event_data: dict[str, Any]
) -> dict[str, Any]:
    log_event = {
        "uuid": event_id,
        "published": _iso_now(),
        "eventType": event_type,
        "version": "0",
        "severity": event_data.get("severity", "INFO"),
        "actor": event_data.get(
            "actor",
            {
                "id": "00u000000000000001",
                "type": "User",
                "alternateId": "admin@example.test",
                "displayName": "Synthetic Administrator",
            },
        ),
        "client": event_data.get(
            "client",
            {"userAgent": {"rawUserAgent": "Nexus-Admin-Twin-Lab/0.4"}, "ipAddress": "192.0.2.10"},
        ),
        "outcome": event_data.get("outcome", {"result": "SUCCESS"}),
        "target": event_data.get("target", []),
        "transaction": {"type": "WEB", "id": f"txn-{uuid4()}", "detail": {}},
        "debugContext": {"debugData": event_data.get("debugData", {})},
    }
    return {
        "eventTypeVersion": "1.0",
        "cloudEventsVersion": "0.1",
        "source": f"https://nexus-admin-twin.test/api/v1/eventHooks/{hook.id}",
        "eventId": event_id,
        "data": {"events": [log_event]},
    }


class WebhookSimulationService:
    """Deterministic, offline webhook behavior derived from public vendor specs."""

    OKTA_TIMEOUT_SECONDS = 3
    OKTA_MAX_RETRIES = 1
    OKTA_RETRYABLE = set(range(500, 512)) - {509}
    FRESHSERVICE_TIMEOUT_SECONDS = 15
    FRESHSERVICE_RETRY_INTERVALS = [180, 300, 540, 1020]

    def __init__(self, session: Session):
        self.session = session

    def _receiver_for_url(self, url: str) -> WebhookReceiver | None:
        return self.session.scalar(select(WebhookReceiver).where(WebhookReceiver.url == url))

    def _planned_response(self, receiver: WebhookReceiver, attempt: int) -> tuple[int | None, int, str | None]:
        plan = receiver.response_plan or []
        item = plan[attempt - 1] if attempt - 1 < len(plan) else {}
        if item.get("effect") == "timeout":
            return None, int(item.get("delay_ms", 99_999)), "timeout"
        return (
            int(item.get("status_code", receiver.default_status_code)),
            int(item.get("delay_ms", receiver.default_delay_ms)),
            None,
        )

    def _record(
        self,
        *,
        provider: str,
        hook_id: str | None,
        receiver: WebhookReceiver,
        event_id: str,
        event_type: str,
        attempt: int,
        scheduled_offset_seconds: int,
        timeout_seconds: int,
        status: str,
        response_status: int | None,
        payload: dict[str, Any],
        error: str | None = None,
    ) -> WebhookDelivery:
        delivery = WebhookDelivery(
            id=f"delivery-{uuid4()}",
            provider=provider,
            hook_id=hook_id,
            receiver_id=receiver.id,
            event_id=event_id,
            event_type=event_type,
            attempt=attempt,
            scheduled_offset_seconds=scheduled_offset_seconds,
            timeout_seconds=timeout_seconds,
            status=status,
            response_status=response_status,
            payload=payload,
            error=error,
            delivered_at=datetime.now(timezone.utc) if status == "succeeded" else None,
        )
        receiver.received_count += 1
        receiver.last_payload = payload
        self.session.add(delivery)
        self.session.flush()
        return delivery

    def deliver_okta(
        self,
        *,
        hook: EventHook,
        event_type: str,
        event_data: dict[str, Any],
        event_id: str | None = None,
        duplicate_count: int = 1,
    ) -> list[WebhookDelivery]:
        if hook.status != "ACTIVE" or event_type not in (hook.subscribed_events or []):
            return []
        receiver = self._receiver_for_url(hook.url)
        if receiver is None:
            raise ValueError(f"webhook receiver not found for {hook.url}")
        logical_event_id = event_id or f"evt-{uuid4()}"
        payload = build_okta_event_hook_payload(
            hook=hook, event_type=event_type, event_id=logical_event_id, event_data=event_data
        )
        records: list[WebhookDelivery] = []
        for duplicate_index in range(max(1, duplicate_count)):
            for attempt in range(1, self.OKTA_MAX_RETRIES + 2):
                response_status, delay_ms, forced_error = self._planned_response(receiver, attempt)
                timed_out = forced_error == "timeout" or delay_ms > self.OKTA_TIMEOUT_SECONDS * 1000
                succeeded = not timed_out and response_status is not None and 200 <= response_status < 300
                record = self._record(
                    provider="okta",
                    hook_id=hook.id,
                    receiver=receiver,
                    event_id=logical_event_id,
                    event_type=event_type,
                    attempt=attempt,
                    scheduled_offset_seconds=0 if attempt == 1 else 60,
                    timeout_seconds=self.OKTA_TIMEOUT_SECONDS,
                    status="succeeded" if succeeded else ("timed_out" if timed_out else "failed"),
                    response_status=response_status,
                    payload=payload,
                    error="receiver timeout" if timed_out else (None if succeeded else f"HTTP {response_status}"),
                )
                records.append(record)
                retryable = timed_out or (response_status in self.OKTA_RETRYABLE if response_status else False)
                if succeeded or not retryable or attempt > self.OKTA_MAX_RETRIES:
                    break
            if duplicate_index + 1 < duplicate_count:
                # A duplicate has the same business event ID but a distinct delivery ID.
                continue
        return records

    @staticmethod
    def _freshservice_condition_matches(workflow: AutomationWorkflow, event_data: dict[str, Any]) -> bool:
        for condition in workflow.conditions or []:
            actual = event_data.get(condition.get("field"))
            operator = condition.get("operator")
            expected = condition.get("value")
            if operator == "in" and actual not in expected:
                return False
            if operator == "equals" and actual != expected:
                return False
        return True

    def deliver_freshservice(
        self,
        *,
        workflow: AutomationWorkflow,
        event_data: dict[str, Any],
        event_id: str | None = None,
    ) -> list[WebhookDelivery]:
        if not workflow.active or not self._freshservice_condition_matches(workflow, event_data):
            return []
        receiver_url = str((workflow.action_config or {}).get("receiver_url", ""))
        receiver = self._receiver_for_url(receiver_url)
        if receiver is None:
            raise ValueError(f"webhook receiver not found for {receiver_url}")
        logical_event_id = event_id or f"fs-event-{uuid4()}"
        payload = {
            "event": workflow.trigger_event,
            "event_id": logical_event_id,
            "workflow_id": workflow.id,
            "ticket": event_data,
            "created_at": _iso_now(),
        }
        records: list[WebhookDelivery] = []
        offsets = [0, *self.FRESHSERVICE_RETRY_INTERVALS]
        for attempt, offset in enumerate(offsets, start=1):
            response_status, delay_ms, forced_error = self._planned_response(receiver, attempt)
            timed_out = forced_error == "timeout" or delay_ms > workflow.timeout_seconds * 1000
            succeeded = not timed_out and response_status is not None and 200 <= response_status < 400
            record = self._record(
                provider="freshservice",
                hook_id=workflow.id,
                receiver=receiver,
                event_id=logical_event_id,
                event_type=workflow.trigger_event,
                attempt=attempt,
                scheduled_offset_seconds=offset,
                timeout_seconds=workflow.timeout_seconds,
                status="succeeded" if succeeded else ("timed_out" if timed_out else "failed"),
                response_status=response_status,
                payload=payload,
                error="receiver timeout" if timed_out else (None if succeeded else f"HTTP {response_status}"),
            )
            records.append(record)
            if succeeded:
                break
        return records

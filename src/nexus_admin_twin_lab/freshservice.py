from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .faults import FaultService
from .models import AutomationWorkflow, Ticket, TicketNote, WebhookDelivery
from .webhooks import WebhookSimulationService

STATUS_TO_CODE = {"open": 2, "in_progress": 2, "pending": 3, "resolved": 4, "closed": 5}
CODE_TO_STATUS = {2: "open", 3: "pending", 4: "resolved", 5: "closed"}
PRIORITY_TO_CODE = {"low": 1, "medium": 2, "high": 3, "urgent": 4}
CODE_TO_PRIORITY = {1: "low", 2: "medium", 3: "high", 4: "urgent"}


def _status_code(value: str | int) -> int:
    if isinstance(value, int):
        return value
    return STATUS_TO_CODE.get(value.lower(), 2)


def _priority_code(value: str | int) -> int:
    if isinstance(value, int):
        return value
    return PRIORITY_TO_CODE.get(value.lower(), 2)


def _status_name(value: str | int) -> str:
    if isinstance(value, int):
        return CODE_TO_STATUS.get(value, "open")
    return value.lower()


def _priority_name(value: str | int) -> str:
    if isinstance(value, int):
        return CODE_TO_PRIORITY.get(value, "medium")
    return value.lower()


def ticket_to_freshservice(ticket: Ticket, include_notes: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": ticket.id,
        "subject": ticket.subject,
        "description": ticket.description,
        "description_text": ticket.description,
        "status": _status_code(ticket.status),
        "priority": _priority_code(ticket.priority),
        "source": 2,
        "type": "Incident",
        "requester_id": 100000001,
        "responder_id": None,
        "group_id": 100000001,
        "custom_fields": ticket.custom_fields or {},
        "tags": ["nexus", "admin-twin-lab", "public-spec"],
        "created_at": ticket.created_at.isoformat(),
        "updated_at": ticket.updated_at.isoformat(),
    }
    if include_notes:
        data["conversations"] = [
            {
                "id": note.id,
                "body": note.body,
                "body_text": note.body,
                "private": note.private,
                "incoming": False,
                "created_at": note.created_at.isoformat(),
            }
            for note in ticket.notes
        ]
    return data


@dataclass(slots=True)
class FreshPage:
    items: list[Ticket]
    page: int
    per_page: int
    total: int


class FreshserviceTwinService:
    def __init__(self, session: Session):
        self.session = session

    def list_tickets(self, *, page: int = 1, per_page: int = 30) -> FreshPage:
        FaultService.apply(FaultService.consume(self.session, provider="freshservice", operation="list_tickets"))
        total = self.session.scalar(select(func.count()).select_from(Ticket)) or 0
        rows = self.session.scalars(
            select(Ticket)
            .order_by(Ticket.updated_at.desc(), Ticket.id.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        ).all()
        return FreshPage(items=rows, page=page, per_page=per_page, total=total)

    def get_ticket(self, ticket_id: int) -> Ticket | None:
        FaultService.apply(FaultService.consume(self.session, provider="freshservice", operation="get_ticket"))
        return self.session.get(Ticket, ticket_id)

    def find_by_dedupe(self, dedupe_key: str) -> Ticket | None:
        return self.session.scalar(select(Ticket).where(Ticket.dedupe_key == dedupe_key))

    def create_ticket(self, data: dict[str, Any]) -> Ticket:
        FaultService.apply(
            FaultService.consume(self.session, provider="freshservice", operation="create_ticket", phase="before")
        )
        custom_fields = dict(data.get("custom_fields", {}))
        if data.get("dedupe_key"):
            custom_fields.setdefault("nexus_dedupe_key", data["dedupe_key"])
        ticket = Ticket(
            subject=data["subject"],
            description=data.get("description", ""),
            status=_status_name(data.get("status", "open")),
            priority=_priority_name(data.get("priority", "medium")),
            dedupe_key=data.get("dedupe_key") or custom_fields.get("nexus_dedupe_key"),
            custom_fields=custom_fields,
            evidence_links=data.get("evidence_links", []),
        )
        self.session.add(ticket)
        self.session.flush()
        FaultService.apply(
            FaultService.consume(self.session, provider="freshservice", operation="create_ticket", phase="after")
        )
        return ticket

    def update_ticket(self, ticket: Ticket, data: dict[str, Any]) -> Ticket:
        FaultService.apply(
            FaultService.consume(self.session, provider="freshservice", operation="update_ticket", phase="before")
        )
        for field in ("subject", "description", "custom_fields"):
            if field in data and data[field] is not None:
                setattr(ticket, field, data[field])
        if data.get("status") is not None:
            ticket.status = _status_name(data["status"])
        if data.get("priority") is not None:
            ticket.priority = _priority_name(data["priority"])
        self.session.flush()
        FaultService.apply(
            FaultService.consume(self.session, provider="freshservice", operation="update_ticket", phase="after")
        )
        return ticket

    def add_note(self, ticket: Ticket, body: str, private: bool = True) -> TicketNote:
        FaultService.apply(
            FaultService.consume(self.session, provider="freshservice", operation="add_note", phase="before")
        )
        note = TicketNote(ticket_id=ticket.id, body=body, private=private)
        self.session.add(note)
        self.session.flush()
        FaultService.apply(
            FaultService.consume(self.session, provider="freshservice", operation="add_note", phase="after")
        )
        return note

    def list_workflows(self) -> list[dict[str, Any]]:
        rows = self.session.scalars(
            select(AutomationWorkflow)
            .where(AutomationWorkflow.provider == "freshservice")
            .order_by(AutomationWorkflow.name)
        ).all()
        return [
            {
                "id": row.id,
                "name": row.name,
                "active": row.active,
                "trigger_event": row.trigger_event,
                "conditions": row.conditions,
                "action_type": row.action_type,
                "action_config": row.action_config,
                "timeout_seconds": row.timeout_seconds,
                "retry_intervals_seconds": row.retry_intervals_seconds,
            }
            for row in rows
        ]

    def simulate_workflow(self, workflow_id: str, event_data: dict[str, Any]) -> list[dict[str, Any]]:
        workflow = self.session.get(AutomationWorkflow, workflow_id)
        if not workflow:
            raise KeyError(workflow_id)
        rows = WebhookSimulationService(self.session).deliver_freshservice(
            workflow=workflow, event_data=event_data
        )
        return [
            {
                "id": row.id,
                "event_id": row.event_id,
                "attempt": row.attempt,
                "scheduled_offset_seconds": row.scheduled_offset_seconds,
                "timeout_seconds": row.timeout_seconds,
                "status": row.status,
                "response_status": row.response_status,
            }
            for row in rows
        ]

    def list_deliveries(self, provider: str | None = None) -> list[dict[str, Any]]:
        stmt = select(WebhookDelivery).order_by(WebhookDelivery.created_at.desc(), WebhookDelivery.attempt)
        if provider:
            stmt = stmt.where(WebhookDelivery.provider == provider)
        rows = self.session.scalars(stmt).all()
        return [
            {
                "id": row.id,
                "provider": row.provider,
                "hook_id": row.hook_id,
                "event_id": row.event_id,
                "event_type": row.event_type,
                "attempt": row.attempt,
                "scheduled_offset_seconds": row.scheduled_offset_seconds,
                "timeout_seconds": row.timeout_seconds,
                "status": row.status,
                "response_status": row.response_status,
                "error": row.error,
            }
            for row in rows
        ]

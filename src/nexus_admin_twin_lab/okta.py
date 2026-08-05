from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .faults import FaultService, ProviderHTTPError
from .models import Application, EventHook, Group, GroupMembership, Identity, ProviderEvent
from .webhooks import WebhookSimulationService


def _encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(str(offset).encode()).decode().rstrip("=")


def _decode_cursor(cursor: str | None) -> int:
    if not cursor:
        return 0
    padding = "=" * (-len(cursor) % 4)
    try:
        return int(base64.urlsafe_b64decode(cursor + padding).decode())
    except Exception as exc:
        raise ProviderHTTPError(400, "invalid pagination cursor") from exc


def identity_to_okta(user: Identity) -> dict[str, Any]:
    return {
        "id": user.provider_ids.get("okta", user.id),
        "status": "ACTIVE"
        if user.status == "active"
        else ("SUSPENDED" if user.status == "suspended" else "DEPROVISIONED"),
        "created": user.created_at.isoformat(),
        "activated": user.created_at.isoformat(),
        "statusChanged": user.updated_at.isoformat(),
        "lastLogin": None,
        "profile": {
            "login": user.primary_email,
            "email": user.primary_email,
            "displayName": user.display_name,
            "firstName": user.display_name.split(" ")[0],
            "lastName": " ".join(user.display_name.split(" ")[1:]),
            "employeeNumber": user.employee_id,
            "department": user.department,
        },
        "credentials": {"provider": {"type": "OKTA", "name": "OKTA"}},
        "_links": {
            "self": {"href": f"/api/v1/users/{user.provider_ids.get('okta', user.id)}"},
            "groups": {"href": f"/api/v1/users/{user.provider_ids.get('okta', user.id)}/groups"},
        },
    }


def group_to_okta(group: Group) -> dict[str, Any]:
    return {
        "id": group.provider_ids.get("okta", group.id),
        "created": group.created_at.isoformat(),
        "lastUpdated": group.updated_at.isoformat(),
        "lastMembershipUpdated": group.updated_at.isoformat(),
        "objectClass": ["okta:user_group"],
        "type": "OKTA_GROUP",
        "profile": {"name": group.name, "description": group.description or ""},
        "_links": {
            "self": {"href": f"/api/v1/groups/{group.provider_ids.get('okta', group.id)}"},
            "users": {"href": f"/api/v1/groups/{group.provider_ids.get('okta', group.id)}/users"},
            "apps": {"href": f"/api/v1/groups/{group.provider_ids.get('okta', group.id)}/apps"},
        },
    }


def application_to_okta(app: Application) -> dict[str, Any]:
    provider_id = app.provider_ids.get("okta", app.id)
    return {
        "id": provider_id,
        "name": app.label.lower().replace(" ", "_"),
        "label": app.label,
        "status": app.status,
        "signOnMode": app.sign_on_mode,
        "created": app.created_at.isoformat(),
        "lastUpdated": app.updated_at.isoformat(),
        "features": ["PUSH_NEW_USERS", "PUSH_PROFILE_UPDATES", "PUSH_USER_DEACTIVATION"],
        "settings": {
            "app": app.settings_json,
            "notifications": {},
            "notes": {"admin": "Synthetic public-spec Admin Twin application"},
        },
        "_embedded": {
            "assignment": {"group": app.assignment_group},
            "provisioning": {"mode": app.provisioning_mode},
        },
        "_links": {
            "self": {"href": f"/api/v1/apps/{provider_id}"},
            "groups": {"href": f"/api/v1/apps/{provider_id}/groups"},
            "users": {"href": f"/api/v1/apps/{provider_id}/users"},
        },
    }


def event_hook_to_okta(hook: EventHook) -> dict[str, Any]:
    return {
        "id": hook.id,
        "name": hook.name,
        "status": hook.status,
        "verificationStatus": hook.verification_status,
        "events": {"type": "EVENT_TYPE", "items": hook.subscribed_events},
        "channel": {
            "type": "HTTP",
            "version": "1.0.0",
            "config": {"uri": hook.url, "headers": []},
        },
        "created": hook.created_at.isoformat(),
        "createdBy": hook.created_by,
        "lastUpdated": hook.updated_at.isoformat(),
        "_links": {
            "self": {"href": f"/api/v1/eventHooks/{hook.id}"},
            "verify": {"href": f"/api/v1/eventHooks/{hook.id}/lifecycle/verify"},
        },
    }


@dataclass(slots=True)
class Page:
    items: list[dict[str, Any]]
    next_cursor: str | None
    page_number: int
    total: int


class OktaTwinService:
    def __init__(self, session: Session):
        self.session = session

    def list_users(self, *, limit: int, after: str | None = None, q: str | None = None) -> Page:
        offset = _decode_cursor(after)
        page_number = offset // limit + 1
        FaultService.apply(
            FaultService.consume(self.session, provider="okta", operation="list_users", page_number=page_number)
        )
        query = select(Identity)
        normalized_q = (q or "").strip().lower()
        if normalized_q:
            escaped_q = normalized_q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_q}%"
            query = query.where(
                or_(
                    func.lower(Identity.display_name).like(pattern, escape="\\"),
                    func.lower(Identity.primary_email).like(pattern, escape="\\"),
                    func.lower(Identity.employee_id).like(pattern, escape="\\"),
                )
            )
        total = self.session.scalar(select(func.count()).select_from(query.subquery())) or 0
        users = self.session.scalars(query.order_by(Identity.id).offset(offset).limit(limit)).all()
        next_offset = offset + len(users)
        return Page(
            items=[identity_to_okta(user) for user in users],
            next_cursor=_encode_cursor(next_offset) if next_offset < total else None,
            page_number=page_number,
            total=total,
        )

    def get_user(self, provider_id: str) -> dict[str, Any] | None:
        user = self.session.scalar(
            select(Identity).where(
                (Identity.id == provider_id) | (Identity.provider_ids["okta"].as_string() == provider_id)
            )
        )
        return identity_to_okta(user) if user else None

    def list_groups(self, *, limit: int, after: str | None = None) -> Page:
        offset = _decode_cursor(after)
        page_number = offset // limit + 1
        FaultService.apply(
            FaultService.consume(self.session, provider="okta", operation="list_groups", page_number=page_number)
        )
        total = self.session.scalar(select(func.count()).select_from(Group)) or 0
        groups = self.session.scalars(select(Group).order_by(Group.name).offset(offset).limit(limit)).all()
        next_offset = offset + len(groups)
        return Page(
            items=[group_to_okta(group) for group in groups],
            next_cursor=_encode_cursor(next_offset) if next_offset < total else None,
            page_number=page_number,
            total=total,
        )

    def get_group(self, group_ref: str) -> Group | None:
        return self.session.scalar(
            select(Group).where(
                (Group.id == group_ref)
                | (Group.name == group_ref)
                | (Group.provider_ids["okta"].as_string() == group_ref)
            )
        )

    def list_group_users(self, *, group_ref: str, limit: int, after: str | None = None) -> Page:
        group = self.get_group(group_ref)
        if not group:
            raise ProviderHTTPError(404, f"group not found: {group_ref}")
        offset = _decode_cursor(after)
        page_number = offset // limit + 1
        FaultService.apply(
            FaultService.consume(
                self.session, provider="okta", operation="list_group_users", page_number=page_number
            )
        )
        total = self.session.scalar(
            select(func.count()).select_from(GroupMembership).where(GroupMembership.group_id == group.id)
        ) or 0
        users = self.session.scalars(
            select(Identity)
            .join(GroupMembership, GroupMembership.identity_id == Identity.id)
            .where(GroupMembership.group_id == group.id)
            .order_by(Identity.id)
            .offset(offset)
            .limit(limit)
        ).all()
        next_offset = offset + len(users)
        return Page(
            items=[identity_to_okta(user) for user in users],
            next_cursor=_encode_cursor(next_offset) if next_offset < total else None,
            page_number=page_number,
            total=total,
        )

    def list_apps(self) -> list[dict[str, Any]]:
        FaultService.apply(FaultService.consume(self.session, provider="okta", operation="list_apps"))
        rows = self.session.scalars(select(Application).order_by(Application.label)).all()
        return [application_to_okta(row) for row in rows]

    def get_app(self, app_ref: str) -> dict[str, Any] | None:
        app = self.session.scalar(
            select(Application).where(
                (Application.id == app_ref)
                | (Application.provider_ids["okta"].as_string() == app_ref)
                | (Application.label == app_ref)
            )
        )
        return application_to_okta(app) if app else None

    def list_event_hooks(self) -> list[dict[str, Any]]:
        rows = self.session.scalars(select(EventHook).order_by(EventHook.name)).all()
        return [event_hook_to_okta(row) for row in rows]

    def get_event_hook(self, hook_id: str) -> EventHook | None:
        return self.session.get(EventHook, hook_id)

    def create_event_hook(self, data: dict[str, Any]) -> EventHook:
        channel = data.get("channel", {})
        config = channel.get("config", {}) if isinstance(channel, dict) else {}
        events = data.get("events", {})
        hook = EventHook(
            id=f"hook-{uuid4()}",
            name=data["name"],
            url=config.get("uri") or data.get("url") or "twin://receiver/okta/default",
            status="INACTIVE",
            verification_status="UNVERIFIED",
            subscribed_events=events.get("items", data.get("subscribed_events", [])),
        )
        self.session.add(hook)
        self.session.flush()
        return hook

    def verify_event_hook(self, hook: EventHook) -> EventHook:
        hook.verification_status = "VERIFIED"
        hook.status = "ACTIVE"
        hook.verified_at = datetime.now(timezone.utc)
        self.session.flush()
        return hook

    def set_event_hook_status(self, hook: EventHook, status: str) -> EventHook:
        hook.status = status
        self.session.flush()
        return hook

    def emit_event(
        self,
        *,
        event_type: str,
        entity_id: str | None,
        event_data: dict[str, Any],
        duplicate_count: int = 1,
    ) -> list[dict[str, Any]]:
        event_id = f"evt-{uuid4()}"
        self.session.add(
            ProviderEvent(
                id=event_id,
                provider="okta",
                event_type=event_type,
                entity_id=entity_id,
                payload=event_data,
            )
        )
        hooks = self.session.scalars(
            select(EventHook).where(EventHook.status == "ACTIVE").order_by(EventHook.id)
        ).all()
        service = WebhookSimulationService(self.session)
        deliveries = []
        for hook in hooks:
            deliveries.extend(
                service.deliver_okta(
                    hook=hook,
                    event_type=event_type,
                    event_data=event_data,
                    event_id=event_id,
                    duplicate_count=duplicate_count,
                )
            )
        return [
            {
                "id": row.id,
                "event_id": row.event_id,
                "hook_id": row.hook_id,
                "attempt": row.attempt,
                "status": row.status,
                "response_status": row.response_status,
                "scheduled_offset_seconds": row.scheduled_offset_seconds,
            }
            for row in deliveries
        ]

    def list_logs(self, *, limit: int = 100) -> list[dict[str, Any]]:
        FaultService.apply(FaultService.consume(self.session, provider="okta", operation="system_log"))
        events = self.session.scalars(
            select(ProviderEvent)
            .where(ProviderEvent.provider == "okta")
            .order_by(ProviderEvent.occurred_at.desc())
            .limit(limit)
        ).all()
        return [
            {
                "uuid": event.id,
                "published": event.occurred_at.isoformat(),
                "eventType": event.event_type,
                "version": "0",
                "severity": "INFO",
                "actor": {
                    "id": "00u000000000000001",
                    "type": "User",
                    "alternateId": "admin@example.test",
                    "displayName": "Synthetic Administrator",
                },
                "outcome": {"result": "SUCCESS"},
                "target": [
                    {
                        "id": event.entity_id,
                        "type": "User" if "user" in event.event_type else "UserGroup",
                        "displayName": event.entity_id,
                    }
                ],
                "debugContext": {"debugData": event.payload},
            }
            for event in events
        ]

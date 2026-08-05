from __future__ import annotations

import base64
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .models import (
    Group,
    Identity,
    ManagedDevice,
    MessageCenterPost,
    MicrosoftLicenseSku,
    ProviderEvent,
    PurviewAuditQuery,
    PurviewAuditRecord,
    ServiceHealthIssue,
    SignInRecord,
)


def encode_skip(offset: int) -> str:
    return base64.urlsafe_b64encode(str(offset).encode()).decode().rstrip("=")


def decode_skip(token: str | None) -> int:
    if not token:
        return 0
    padding = "=" * (-len(token) % 4)
    return int(base64.urlsafe_b64decode(token + padding).decode())


def odata_page(
    *,
    items: list[dict[str, Any]],
    context: str,
    base_url: str,
    top: int,
    offset: int,
    total: int,
    include_count: bool = False,
    continuation_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"@odata.context": context, "value": items}
    if include_count:
        payload["@odata.count"] = total
    next_offset = offset + len(items)
    if next_offset < total:
        separator = "&" if "?" in base_url else "?"
        params = [("$top", str(top)), *(continuation_params or {}).items(), ("$skiptoken", encode_skip(next_offset))]
        payload["@odata.nextLink"] = f"{base_url}{separator}{urlencode(params, safe='$\"')}"
    return payload


def identity_to_graph(identity: Identity) -> dict[str, Any]:
    return {
        "id": identity.provider_ids.get("entra", identity.id),
        "accountEnabled": identity.status == "active",
        "displayName": identity.display_name,
        "mail": identity.primary_email,
        "userPrincipalName": identity.primary_email,
        "department": identity.department,
        "employeeId": identity.employee_id,
        "userType": identity.provider_ids.get("microsoft_user_type", "Member"),
        "assignedLicenseDisplayNames": identity.provider_ids.get("microsoft_license_display_names", []),
        "onPremisesSyncEnabled": False,
    }


def group_to_graph(group: Group) -> dict[str, Any]:
    return {
        "id": f"entra-{group.id}",
        "displayName": group.name,
        "description": group.description,
        "mailEnabled": False,
        "securityEnabled": True,
        "groupTypes": [],
    }


class MicrosoftTwinService:
    def __init__(self, session: Session):
        self.session = session

    def list_users(
        self,
        *,
        top: int,
        skiptoken: str | None,
        base_url: str,
        search: str | None = None,
        include_count: bool = False,
    ) -> dict[str, Any]:
        offset = decode_skip(skiptoken)
        query = select(Identity)
        search_term = (search or "").strip()
        if len(search_term) >= 2 and search_term.startswith('"') and search_term.endswith('"'):
            search_term = search_term[1:-1].strip()
        if search_term:
            escaped_term = search_term.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped_term}%"
            query = query.where(
                or_(
                    func.lower(Identity.display_name).like(pattern, escape="\\"),
                    func.lower(Identity.primary_email).like(pattern, escape="\\"),
                    func.lower(Identity.employee_id).like(pattern, escape="\\"),
                )
            )
        total = self.session.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = self.session.scalars(query.order_by(Identity.id).offset(offset).limit(top)).all()
        continuation_params: dict[str, str] = {}
        if search is not None:
            continuation_params["$search"] = search
        if include_count:
            continuation_params["$count"] = "true"
        return odata_page(
            items=[identity_to_graph(row) for row in rows],
            context="https://graph.microsoft.com/v1.0/$metadata#users",
            base_url=base_url,
            top=top,
            offset=offset,
            total=total,
            include_count=include_count,
            continuation_params=continuation_params,
        )

    def list_groups(self, *, top: int, skiptoken: str | None, base_url: str) -> dict[str, Any]:
        offset = decode_skip(skiptoken)
        total = self.session.scalar(select(func.count()).select_from(Group)) or 0
        rows = self.session.scalars(select(Group).order_by(Group.name).offset(offset).limit(top)).all()
        return odata_page(
            items=[group_to_graph(row) for row in rows],
            context="https://graph.microsoft.com/v1.0/$metadata#groups",
            base_url=base_url,
            top=top,
            offset=offset,
            total=total,
        )

    def list_skus(self) -> dict[str, Any]:
        rows = self.session.scalars(select(MicrosoftLicenseSku).order_by(MicrosoftLicenseSku.display_name)).all()
        return {
            "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#subscribedSkus",
            "value": [
                {
                    "id": row.id,
                    "skuPartNumber": row.sku_part_number,
                    "prepaidUnits": {
                        "enabled": row.enabled_units,
                        "consumed": row.consumed_units,
                        "suspended": row.suspended_units,
                        "warning": row.warning_units,
                    },
                    "consumedUnits": row.consumed_units,
                    "servicePlans": row.service_plans,
                }
                for row in rows
            ],
        }

    def list_devices(self, *, top: int, skiptoken: str | None, base_url: str) -> dict[str, Any]:
        offset = decode_skip(skiptoken)
        total = self.session.scalar(select(func.count()).select_from(ManagedDevice)) or 0
        rows = self.session.scalars(select(ManagedDevice).order_by(ManagedDevice.device_name).offset(offset).limit(top)).all()
        items = [
            {
                "id": row.provider_ids.get("intune", row.id),
                "deviceName": row.device_name,
                "operatingSystem": row.operating_system,
                "osVersion": row.os_version,
                "complianceState": row.compliance_state,
                "managementState": row.management_state,
                "managedDeviceOwnerType": row.ownership,
                "model": row.model,
                "serialNumber": row.serial_number,
                "lastSyncDateTime": row.last_sync_at.isoformat(),
                "userId": row.identity_id,
            }
            for row in rows
        ]
        return odata_page(
            items=items,
            context="https://graph.microsoft.com/v1.0/$metadata#deviceManagement/managedDevices",
            base_url=base_url,
            top=top,
            offset=offset,
            total=total,
        )

    def list_signins(self, *, top: int, skiptoken: str | None, base_url: str) -> dict[str, Any]:
        offset = decode_skip(skiptoken)
        total = self.session.scalar(select(func.count()).select_from(SignInRecord)) or 0
        rows = self.session.scalars(select(SignInRecord).order_by(SignInRecord.created_at.desc()).offset(offset).limit(top)).all()
        items = [
            {
                "id": row.id,
                "createdDateTime": row.created_at.isoformat(),
                "userPrincipalName": row.user_principal_name,
                "appDisplayName": row.app_display_name,
                "ipAddress": row.ip_address,
                "location": row.location,
                "status": {"errorCode": row.status_code, "failureReason": row.failure_reason},
                "riskLevelAggregated": row.risk_level,
                "riskState": row.risk_state,
                "conditionalAccessStatus": row.conditional_access_status,
                "authenticationDetails": [row.mfa_detail],
                "deviceDetail": row.device_detail,
            }
            for row in rows
        ]
        return odata_page(
            items=items,
            context="https://graph.microsoft.com/v1.0/$metadata#auditLogs/signIns",
            base_url=base_url,
            top=top,
            offset=offset,
            total=total,
        )

    def list_directory_audits(self) -> dict[str, Any]:
        rows = self.session.scalars(
            select(ProviderEvent).where(ProviderEvent.provider == "okta").order_by(ProviderEvent.occurred_at.desc()).limit(50)
        ).all()
        return {
            "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#auditLogs/directoryAudits",
            "value": [
                {
                    "id": f"entra-audit-{row.id}",
                    "activityDateTime": row.occurred_at.isoformat(),
                    "activityDisplayName": row.event_type,
                    "category": "UserManagement",
                    "result": "success",
                    "targetResources": [{"id": row.entity_id, "displayName": row.entity_id}],
                    "additionalDetails": [{"key": key, "value": str(value)} for key, value in row.payload.items()],
                }
                for row in rows
            ],
        }

    def list_service_health(self) -> dict[str, Any]:
        rows = self.session.scalars(select(ServiceHealthIssue).order_by(ServiceHealthIssue.updated_at.desc())).all()
        return {
            "value": [
                {
                    "id": row.id,
                    "service": row.service,
                    "title": row.title,
                    "status": row.status,
                    "classification": row.classification,
                    "impactDescription": row.impact_description,
                    "lastModifiedDateTime": row.updated_at.isoformat(),
                }
                for row in rows
            ]
        }

    def list_message_center(self) -> dict[str, Any]:
        rows = self.session.scalars(select(MessageCenterPost).order_by(MessageCenterPost.published_at.desc())).all()
        return {
            "value": [
                {
                    "id": row.id,
                    "title": row.title,
                    "category": row.category,
                    "severity": row.severity,
                    "services": row.services,
                    "body": {"contentType": "text", "content": row.body},
                    "startDateTime": row.published_at.isoformat(),
                }
                for row in rows
            ]
        }

    def create_audit_query(self, payload: dict[str, Any]) -> PurviewAuditQuery:
        start = payload.get("filterStartDateTime") or payload.get("filter_start")
        end = payload.get("filterEndDateTime") or payload.get("filter_end")
        now = datetime.now(timezone.utc)
        query = PurviewAuditQuery(
            id=f"audit-query-{uuid4()}",
            display_name=payload.get("displayName", "Synthetic Purview audit search"),
            status="notStarted",
            filter_start=datetime.fromisoformat(str(start).replace("Z", "+00:00")) if start else now,
            filter_end=datetime.fromisoformat(str(end).replace("Z", "+00:00")) if end else now,
            user_principal_names=payload.get("userPrincipalNameFilters", []),
            operations=payload.get("operationFilters", []),
            record_types=payload.get("recordTypeFilters", []),
        )
        self.session.add(query)
        self.session.flush()
        return query

    def _matching_audit_stmt(self, query: PurviewAuditQuery):
        stmt = select(PurviewAuditRecord).where(
            PurviewAuditRecord.occurred_at >= query.filter_start,
            PurviewAuditRecord.occurred_at <= query.filter_end,
        )
        if query.user_principal_names:
            stmt = stmt.where(PurviewAuditRecord.user_principal_name.in_(query.user_principal_names))
        if query.operations:
            stmt = stmt.where(PurviewAuditRecord.operation.in_(query.operations))
        if query.record_types:
            stmt = stmt.where(PurviewAuditRecord.record_type.in_(query.record_types))
        return stmt

    def get_audit_query(self, query_id: str) -> PurviewAuditQuery | None:
        query = self.session.get(PurviewAuditQuery, query_id)
        if not query:
            return None
        query.poll_count += 1
        if query.poll_count == 1:
            query.status = "running"
        elif query.poll_count >= 2:
            query.status = "succeeded"
            query.completed_at = datetime.now(timezone.utc)
            query.result_count = len(self.session.scalars(self._matching_audit_stmt(query)).all())
        self.session.flush()
        return query

    @staticmethod
    def audit_query_to_graph(query: PurviewAuditQuery) -> dict[str, Any]:
        return {
            "id": query.id,
            "displayName": query.display_name,
            "status": query.status,
            "filterStartDateTime": query.filter_start.isoformat(),
            "filterEndDateTime": query.filter_end.isoformat(),
            "userPrincipalNameFilters": query.user_principal_names,
            "operationFilters": query.operations,
            "recordTypeFilters": query.record_types,
            "recordCount": query.result_count,
            "createdDateTime": query.created_at.isoformat(),
            "completedDateTime": query.completed_at.isoformat() if query.completed_at else None,
        }

    def list_audit_records(
        self, *, query: PurviewAuditQuery, top: int, skiptoken: str | None, base_url: str
    ) -> dict[str, Any]:
        offset = decode_skip(skiptoken)
        all_rows = self.session.scalars(self._matching_audit_stmt(query).order_by(PurviewAuditRecord.occurred_at)).all()
        rows = all_rows[offset : offset + top]
        items = [
            {
                "id": row.id,
                "createdDateTime": row.occurred_at.isoformat(),
                "userPrincipalName": row.user_principal_name,
                "operation": row.operation,
                "service": row.workload,
                "recordType": row.record_type,
                "objectId": row.object_id,
                "auditData": row.audit_data,
            }
            for row in rows
        ]
        return odata_page(
            items=items,
            context="https://graph.microsoft.com/v1.0/$metadata#security/auditLog/queries/records",
            base_url=base_url,
            top=top,
            offset=offset,
            total=len(all_rows),
        )

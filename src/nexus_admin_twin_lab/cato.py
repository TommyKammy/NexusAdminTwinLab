from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import CatoAuditRecord, CatoEvent, CatoSite


class CatoTwinService:
    def __init__(self, session: Session):
        self.session = session

    def account_snapshot(self) -> dict[str, Any]:
        sites = self.session.scalars(select(CatoSite).order_by(CatoSite.name)).all()
        return {
            "sites": [
                {
                    "id": site.id,
                    "name": site.name,
                    "type": site.site_type,
                    "connectivityStatus": site.connectivity_status,
                    "popName": site.pop_name,
                    "socketStatus": site.socket_status,
                    "haStatus": site.ha_status,
                    "interfaces": site.interfaces,
                    "lastModified": site.updated_at.isoformat(),
                }
                for site in sites
            ]
        }

    def account_metrics(self, site_ids: list[str] | None = None) -> dict[str, Any]:
        stmt = select(CatoSite).order_by(CatoSite.name)
        if site_ids:
            stmt = stmt.where(CatoSite.id.in_(site_ids))
        sites = self.session.scalars(stmt).all()
        return {
            "sites": [
                {
                    "id": site.id,
                    "name": site.name,
                    "metrics": site.metrics,
                    "from": "2026-08-01T00:00:00Z",
                    "to": "2026-08-01T01:00:00Z",
                    "granularity": "PT5M",
                }
                for site in sites
            ]
        }

    def events_feed(self, marker: str | None = None, limit: int = 100) -> dict[str, Any]:
        offset = int(marker or 0)
        all_rows = self.session.scalars(select(CatoEvent).order_by(CatoEvent.occurred_at, CatoEvent.id)).all()
        rows = all_rows[offset : offset + limit]
        next_offset = offset + len(rows)
        return {
            "marker": str(next_offset) if next_offset < len(all_rows) else None,
            "fetchedCount": len(rows),
            "hasMore": next_offset < len(all_rows),
            "records": [
                {
                    "id": row.id,
                    "time": row.occurred_at.isoformat(),
                    "siteId": row.site_id,
                    "eventType": row.event_type,
                    "subType": row.subtype,
                    "severity": row.severity,
                    "message": row.event_message,
                    "fields": row.fields,
                }
                for row in rows
            ],
        }

    def audit_feed(self, marker: str | None = None, limit: int = 100) -> dict[str, Any]:
        offset = int(marker or 0)
        all_rows = self.session.scalars(select(CatoAuditRecord).order_by(CatoAuditRecord.occurred_at, CatoAuditRecord.id)).all()
        rows = all_rows[offset : offset + limit]
        next_offset = offset + len(rows)
        return {
            "marker": str(next_offset) if next_offset < len(all_rows) else None,
            "fetchedCount": len(rows),
            "hasMore": next_offset < len(all_rows),
            "records": [
                {
                    "id": row.id,
                    "time": row.occurred_at.isoformat(),
                    "adminName": row.admin_name,
                    "operation": row.operation,
                    "objectName": row.object_name,
                    "changes": row.changes,
                }
                for row in rows
            ],
        }

    def execute(self, query: str, variables: dict[str, Any] | None = None) -> tuple[dict[str, Any], str]:
        variables = variables or {}
        if "accountSnapshot" in query:
            return {"data": {"accountSnapshot": self.account_snapshot()}}, "accountSnapshot"
        if "accountMetrics" in query:
            site_ids = variables.get("siteIDs") or variables.get("siteIds")
            return {"data": {"accountMetrics": self.account_metrics(site_ids)}}, "accountMetrics"
        if "eventsFeed" in query:
            return {
                "data": {
                    "eventsFeed": self.events_feed(
                        marker=variables.get("marker"), limit=int(variables.get("limit", 100))
                    )
                }
            }, "eventsFeed"
        if "auditFeed" in query:
            return {
                "data": {
                    "auditFeed": self.audit_feed(
                        marker=variables.get("marker"), limit=int(variables.get("limit", 100))
                    )
                }
            }, "auditFeed"
        return {
            "errors": [
                {
                    "message": "Unsupported public-spec Twin query",
                    "extensions": {"code": "GRAPHQL_VALIDATION_FAILED"},
                }
            ]
        }, "unknown"

    @staticmethod
    def rate_limit(operation: str) -> tuple[int, int]:
        limits = {
            "accountSnapshot": (30, 60),
            "accountMetrics": (15, 60),
            "eventsFeed": (100, 60),
            "auditFeed": (5, 60),
        }
        return limits.get(operation, (30, 60))

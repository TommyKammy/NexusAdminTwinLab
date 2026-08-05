from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .faults import FaultService
from .models import (
    Application,
    AuditEntry,
    AutomationWorkflow,
    CatoAuditRecord,
    CatoEvent,
    CatoSite,
    EventHook,
    FaultRule,
    Group,
    GroupMembership,
    Identity,
    IdempotencyRecord,
    LabState,
    LedgerImport,
    LicenseEntitlement,
    LicenseSnapshot,
    ManagedDevice,
    MessageCenterPost,
    MicrosoftLicenseSku,
    OutboxEvent,
    ProviderEvent,
    PurviewAuditQuery,
    PurviewAuditRecord,
    ScenarioRun,
    ServiceHealthIssue,
    SignInRecord,
    Ticket,
    TicketNote,
    WebhookDelivery,
    WebhookReceiver,
    WorkflowRun,
)
from .workflow import public_workflow_error, public_workflow_result


RESET_MODELS = [
    WebhookDelivery,
    AutomationWorkflow,
    EventHook,
    WebhookReceiver,
    PurviewAuditQuery,
    PurviewAuditRecord,
    SignInRecord,
    ManagedDevice,
    MicrosoftLicenseSku,
    ServiceHealthIssue,
    MessageCenterPost,
    CatoAuditRecord,
    CatoEvent,
    CatoSite,
    Application,
    TicketNote,
    Ticket,
    LicenseSnapshot,
    WorkflowRun,
    AuditEntry,
    IdempotencyRecord,
    OutboxEvent,
    ProviderEvent,
    FaultRule,
    LedgerImport,
    LicenseEntitlement,
    GroupMembership,
    Group,
    Identity,
    LabState,
]



def _seed_extended_surfaces(session: Session, *, scenario_name: str, active_ids: list[str]) -> None:
    """Seed public-spec-derived synthetic state for all Admin Dashboard surfaces."""

    applications = [
        ("app-cato", "Cato", "App_Cato", "SAML_2_0", "SCIM"),
        ("app-box", "Box", "App_Box", "SAML_2_0", "SCIM"),
        ("app-zoom", "Zoom", "App_Zoom", "SAML_2_0", "SCIM"),
    ]
    for index, (app_id, label, group, sign_on, provisioning) in enumerate(applications, start=1):
        session.add(
            Application(
                id=app_id,
                provider="okta",
                label=label,
                status="ACTIVE",
                assignment_group=group,
                provisioning_mode=provisioning,
                sign_on_mode=sign_on,
                provider_ids={"okta": f"0oa{index:017d}"},
                settings_json={"tenant": f"{label.lower()}-synthetic", "profile": "public-spec-v1"},
            )
        )

    session.add_all(
        [
            WebhookReceiver(
                id="receiver-okta-default",
                name="Nexus Okta Event Receiver",
                provider="okta",
                url="twin://receiver/okta/default",
                response_plan=[],
                default_status_code=204,
            ),
            WebhookReceiver(
                id="receiver-freshservice-default",
                name="Nexus Freshservice Workflow Receiver",
                provider="freshservice",
                url="twin://receiver/freshservice/default",
                response_plan=[],
                default_status_code=204,
            ),
        ]
    )
    session.add(
        EventHook(
            id="hook-okta-license",
            provider="okta",
            name="Nexus identity and group events",
            url="twin://receiver/okta/default",
            status="ACTIVE",
            verification_status="VERIFIED",
            subscribed_events=[
                "group.user_membership.add",
                "group.user_membership.remove",
                "user.lifecycle.deactivate",
            ],
            verified_at=datetime.now(timezone.utc),
        )
    )
    session.add(
        AutomationWorkflow(
            id="fs-workflow-license-alert",
            provider="freshservice",
            name="Notify Nexus when a high-priority ticket is created",
            active=True,
            trigger_event="ticket.created",
            conditions=[{"field": "priority", "operator": "in", "value": ["high", "urgent"]}],
            action_type="webhook",
            action_config={"receiver_url": "twin://receiver/freshservice/default", "method": "POST"},
            timeout_seconds=15,
            retry_intervals_seconds=[180, 300, 540, 1020],
        )
    )

    session.add_all(
        [
            MicrosoftLicenseSku(
                id="sku-m365-e3",
                sku_part_number="SPE_E3",
                display_name="Microsoft 365 E3",
                enabled_units=500,
                consumed_units=468,
                warning_units=20,
                service_plans=[{"servicePlanName": "INTUNE_A", "provisioningStatus": "Success"}],
            ),
            MicrosoftLicenseSku(
                id="sku-entra-p1",
                sku_part_number="AAD_PREMIUM",
                display_name="Microsoft Entra ID P1",
                enabled_units=480,
                consumed_units=446,
                warning_units=20,
                service_plans=[{"servicePlanName": "AAD_PREMIUM", "provisioningStatus": "Success"}],
            ),
            MicrosoftLicenseSku(
                id="sku-copilot",
                sku_part_number="MICROSOFT_365_COPILOT",
                display_name="Microsoft 365 Copilot",
                enabled_units=25,
                consumed_units=18,
                warning_units=3,
                service_plans=[{"servicePlanName": "COPILOT", "provisioningStatus": "Success"}],
            ),
        ]
    )
    device_sync_base = datetime.now(timezone.utc)
    for index in range(1, 13):
        identity_id = active_ids[(index - 1) % max(len(active_ids), 1)] if active_ids else None
        session.add(
            ManagedDevice(
                id=f"device-{index:04d}",
                device_name=f"ATL-WIN-{index:04d}",
                identity_id=identity_id,
                operating_system="Windows",
                os_version="11.0.26100",
                compliance_state="noncompliant" if index in {4, 11} else "compliant",
                management_state="managed",
                ownership="company",
                model="Synthetic Enterprise PC",
                serial_number=f"ATL-SN-{index:06d}",
                provider_ids={"entra": f"entra-device-{index:04d}", "intune": f"intune-{index:04d}"},
                last_sync_at=device_sync_base - timedelta(minutes=index * 17),
            )
        )
    for index in range(1, 9):
        identity_num = index
        risky = index in {3, 7}
        session.add(
            SignInRecord(
                id=f"signin-{index:04d}",
                identity_id=f"idn-{identity_num:05d}",
                user_principal_name=f"user{identity_num:05d}@example.test",
                app_display_name="Microsoft 365 Portal" if index % 2 else "Exchange Online",
                ip_address="198.51.100.25" if not risky else "203.0.113.77",
                location={"city": "Tokyo" if not risky else "Singapore", "countryOrRegion": "JP" if not risky else "SG"},
                status_code=0,
                risk_level="medium" if risky else "none",
                risk_state="atRisk" if risky else "none",
                conditional_access_status="success",
                mfa_detail={"succeeded": True, "method": "Authenticator notification"},
                device_detail={"isManaged": not risky, "operatingSystem": "Windows"},
            )
        )
    workloads = ["Exchange", "SharePoint", "OneDrive", "MicrosoftTeams", "AzureActiveDirectory"]
    operations = ["MailItemsAccessed", "FileDownloaded", "FileAccessed", "MessageSent", "Update user"]
    for index in range(1, 31):
        identity_num = ((index - 1) % 5) + 1
        session.add(
            PurviewAuditRecord(
                id=f"audit-record-{index:05d}",
                user_principal_name=f"user{identity_num:05d}@example.test",
                operation=operations[(index - 1) % len(operations)],
                workload=workloads[(index - 1) % len(workloads)],
                object_id=f"object-{index:05d}",
                record_type=workloads[(index - 1) % len(workloads)],
                audit_data={"ResultStatus": "Succeeded", "ClientIP": "198.51.100.25", "Scenario": scenario_name},
            )
        )
    session.add_all(
        [
            ServiceHealthIssue(
                id="health-exo-001",
                service="Exchange Online",
                title="Synthetic advisory: delayed message trace data",
                status="serviceDegradation",
                classification="advisory",
                impact_description="A synthetic subset of administrators may see delayed reporting data.",
            ),
            MessageCenterPost(
                id="MC000001",
                title="Synthetic change: updated admin center reporting experience",
                category="planForChange",
                severity="normal",
                services=["Microsoft 365 admin center"],
                body="Public-spec-derived synthetic announcement for the Admin Twin Lab.",
            ),
        ]
    )

    site_definitions = [
        ("site-maebashi", "Maebashi", "CONNECTED", 0.2, 18.4, 1.1),
        ("site-tokyo", "Tokyo HQ", "DEGRADED", 3.8, 44.2, 8.7),
        ("site-osaka", "Osaka", "CONNECTED", 0.1, 21.7, 1.5),
        ("site-toyama", "Toyama Factory", "DISCONNECTED", 100.0, 0.0, 0.0),
    ]
    for index, (site_id, name, status, loss, latency, jitter) in enumerate(site_definitions, start=1):
        interfaces = [
            {"name": "WAN1", "role": "PRIMARY", "status": "DOWN" if status == "DISCONNECTED" else "CONNECTED", "provider": "ISP-A"},
            {"name": "WAN2", "role": "SECONDARY", "status": "CONNECTED" if status != "DISCONNECTED" else "DOWN", "provider": "ISP-B"},
        ]
        session.add(
            CatoSite(
                id=site_id,
                name=name,
                connectivity_status=status,
                pop_name="Tokyo",
                socket_status="UNREACHABLE" if status == "DISCONNECTED" else "OPERATIONAL",
                ha_status="DEGRADED" if status != "CONNECTED" else "READY",
                interfaces=interfaces,
                metrics={"packetLossPercent": loss, "latencyMs": latency, "jitterMs": jitter, "throughputMbps": 85 - index * 7},
            )
        )
        session.add(
            CatoEvent(
                id=f"cato-event-{index:04d}",
                site_id=site_id,
                event_type="Connectivity",
                subtype=status.title(),
                severity="ERROR" if status == "DISCONNECTED" else ("WARNING" if status == "DEGRADED" else "INFO"),
                event_message=f"{name} connectivity state changed to {status}",
                fields={"pop": "Tokyo", "socket": "Socket X1500"},
            )
        )
    session.add(
        CatoAuditRecord(
            id="cato-audit-0001",
            admin_name="Synthetic Administrator",
            operation="UPDATE_SITE",
            object_name="Tokyo HQ",
            changes={"description": {"from": "", "to": "Primary office"}},
        )
    )


class ScenarioNotFoundError(FileNotFoundError):
    pass


class ScenarioService:
    def __init__(self, scenario_dir: Path):
        self.scenario_dir = scenario_dir

    def _path(self, name: str) -> Path:
        path = self.scenario_dir / f"{name}.yaml"
        if not path.is_file():
            raise ScenarioNotFoundError(name)
        return path

    def load(self, name: str) -> dict[str, Any]:
        data = yaml.safe_load(self._path(name).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("metadata", {}).get("name") != name:
            raise ValueError(f"invalid scenario definition: {name}")
        return data

    def list(self) -> list[dict[str, Any]]:
        scenarios: list[dict[str, Any]] = []
        for path in sorted(self.scenario_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            metadata = data.get("metadata", {})
            scenarios.append(
                {
                    "name": metadata.get("name", path.stem),
                    "title": metadata.get("title", path.stem),
                    "description": metadata.get("description", ""),
                    "tags": metadata.get("tags", []),
                    "expected": data.get("expected", {}),
                }
            )
        return scenarios

    def current_name(self, session: Session) -> str | None:
        state = session.get(LabState, "current_scenario")
        return state.value.get("name") if state else None

    def activate(self, session: Session, name: str, *, force: bool = True) -> ScenarioRun:
        data = self.load(name)
        if not force and self.current_name(session):
            raise ValueError("a scenario is already active")
        for model in RESET_MODELS:
            session.execute(delete(model))
        session.flush()

        spec = data.get("spec", {})
        pool = spec.get("identity_pool", {})
        count = int(pool.get("count", 1000))
        inactive_count = int(pool.get("inactive", 0))
        suspended_count = int(pool.get("suspended", 0))
        if inactive_count + suspended_count > count:
            raise ValueError("inactive + suspended exceeds identity count")
        active_count = count - inactive_count - suspended_count

        active_ids: list[str] = []
        inactive_ids: list[str] = []
        suspended_ids: list[str] = []
        for index in range(1, count + 1):
            if index <= active_count:
                status = "active"
                active_ids.append(f"idn-{index:05d}")
            elif index <= active_count + inactive_count:
                status = "inactive"
                inactive_ids.append(f"idn-{index:05d}")
            else:
                status = "suspended"
                suspended_ids.append(f"idn-{index:05d}")
            identity_id = f"idn-{index:05d}"
            identity = Identity(
                id=identity_id,
                employee_id=f"E{index:06d}",
                display_name=f"Synthetic User {index:05d}",
                primary_email=f"user{index:05d}@example.test",
                status=status,
                department=f"Department-{((index - 1) % 10) + 1:02d}",
                provider_ids={
                    "okta": f"00u{index:017d}",
                    "entra": f"entra-{index:05d}",
                    "microsoft_user_type": "Guest" if index % 50 == 0 else "Member",
                    "microsoft_license_display_names": (
                        ["Microsoft 365 E3", "Microsoft Entra ID P1"]
                        if status == "active" and index % 5 == 0
                        else ["Microsoft 365 E3"]
                        if status == "active"
                        else []
                    ),
                },
            )
            session.add(identity)
        session.flush()

        for group_index, group_data in enumerate(spec.get("groups", []), start=1):
            group_id = f"grp-{group_index:04d}"
            group = Group(
                id=group_id,
                name=group_data["name"],
                type=group_data.get("type", "application_assignment"),
                description=group_data.get("description", "Synthetic application assignment group"),
                provider_ids={"okta": f"00g{group_index:017d}"},
            )
            session.add(group)
            session.flush()
            members = (
                active_ids[: int(group_data.get("active_members", 0))]
                + inactive_ids[: int(group_data.get("inactive_members", 0))]
                + suspended_ids[: int(group_data.get("suspended_members", 0))]
            )
            for identity_id in members:
                session.add(GroupMembership(group_id=group_id, identity_id=identity_id))
        session.flush()

        source_hash = f"scenario:{name}"
        for license_data in spec.get("licenses", []):
            last_confirmed = license_data.get("last_confirmed_at")
            last_confirmed_at = (
                datetime.fromisoformat(str(last_confirmed).replace("Z", "+00:00"))
                if last_confirmed
                else datetime.now(timezone.utc)
            )
            entitlement = LicenseEntitlement(
                id=f"lic-{license_data['system_id']}",
                system_id=license_data["system_id"],
                okta_group=license_data["okta_group"],
                sku=license_data["sku"],
                purchased_quantity=int(license_data["purchased_quantity"]),
                warning_threshold_percent=license_data.get("warning_threshold_percent"),
                critical_threshold_percent=float(license_data.get("critical_threshold_percent", 5.0)),
                owner=license_data.get("owner", "IT Infrastructure"),
                last_confirmed_at=last_confirmed_at,
                source_filename=f"scenario-{name}.yaml",
                source_hash=source_hash,
                active=True,
            )
            session.add(entitlement)

        for fault in spec.get("faults", []):
            FaultService.create(session, fault)

        _seed_extended_surfaces(session, scenario_name=name, active_ids=active_ids)

        session.add(
            ProviderEvent(
                id=f"okta-log-{uuid4()}",
                provider="okta",
                event_type="system.scenario.activate",
                entity_id=name,
                payload={"scenario": name},
            )
        )
        state = LabState(key="current_scenario", value={"name": name, "virtual_time": spec.get("clock", {}).get("start_at")})
        session.add(state)
        run = ScenarioRun(
            id=f"scnrun-{uuid4()}",
            scenario_name=name,
            status="active",
            seed=int(spec.get("seed", 0)),
            summary={
                "identity_count": count,
                "active_count": active_count,
                "inactive_count": inactive_count,
                "suspended_count": suspended_count,
                "group_count": len(spec.get("groups", [])),
                "license_count": len(spec.get("licenses", [])),
                "fault_count": len(spec.get("faults", [])),
            },
        )
        session.add(run)
        session.flush()
        return run

    @staticmethod
    def state_summary(session: Session) -> dict[str, Any]:
        current = session.get(LabState, "current_scenario")
        identities = session.scalar(select(func.count()).select_from(Identity)) or 0
        groups = session.scalars(select(Group).order_by(Group.name)).all()
        entitlements = session.scalars(
            select(LicenseEntitlement).where(LicenseEntitlement.active.is_(True)).order_by(LicenseEntitlement.system_id)
        ).all()
        tickets = session.scalars(select(Ticket).order_by(Ticket.updated_at.desc(), Ticket.id.desc())).all()
        runs = session.scalars(select(WorkflowRun).order_by(WorkflowRun.started_at.desc()).limit(20)).all()
        faults = session.scalars(select(FaultRule).where(FaultRule.active.is_(True)).order_by(FaultRule.created_at)).all()
        group_rows = []
        for group in groups:
            active_members = session.scalar(
                select(func.count())
                .select_from(GroupMembership)
                .join(Identity, Identity.id == GroupMembership.identity_id)
                .where(GroupMembership.group_id == group.id, Identity.status == "active")
            ) or 0
            total_members = session.scalar(
                select(func.count()).select_from(GroupMembership).where(GroupMembership.group_id == group.id)
            ) or 0
            group_rows.append(
                {"id": group.id, "name": group.name, "active_members": active_members, "total_members": total_members}
            )
        return {
            "scenario": current.value if current else None,
            "counts": {
                "identities": identities,
                "groups": len(groups),
                "licenses": len(entitlements),
                "tickets": len(tickets),
                "active_faults": len(faults),
            },
            "groups": group_rows,
            "licenses": [
                {
                    "system_id": row.system_id,
                    "okta_group": row.okta_group,
                    "sku": row.sku,
                    "purchased_quantity": row.purchased_quantity,
                    "critical_threshold_percent": row.critical_threshold_percent,
                    "source_hash": row.source_hash,
                }
                for row in entitlements
            ],
            "tickets": [
                {
                    "id": ticket.id,
                    "subject": ticket.subject,
                    "status": ticket.status,
                    "priority": ticket.priority,
                    "dedupe_key": ticket.dedupe_key,
                    "updated_at": ticket.updated_at.isoformat(),
                    "notes": len(ticket.notes),
                }
                for ticket in tickets
            ],
            "runs": [
                {
                    "id": run.id,
                    "workflow": run.workflow,
                    "status": run.status,
                    "scenario_name": run.scenario_name,
                    "retry_count": run.retry_count,
                    "started_at": run.started_at.isoformat(),
                    "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                    "result": public_workflow_result(session, run),
                    "error": public_workflow_error(run),
                    "evidence_path": run.evidence_path,
                }
                for run in runs
            ],
            "faults": [
                {
                    "id": fault.id,
                    "provider": fault.provider,
                    "operation": fault.operation,
                    "effect": fault.effect,
                    "phase": fault.phase,
                    "page_number": fault.page_number,
                    "remaining_triggers": fault.remaining_triggers,
                }
                for fault in faults
            ],
        }

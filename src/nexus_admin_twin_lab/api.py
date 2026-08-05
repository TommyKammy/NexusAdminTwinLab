from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any, Generator

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .cato import CatoTwinService
from .compatibility import CompatibilityCatalog
from .evaluation import EvaluationService
from .evidence import EvidenceService
from .faults import FaultService, ProviderHTTPError
from .freshservice import FreshserviceTwinService, ticket_to_freshservice
from .ledger import import_ledger
from .microsoft import MicrosoftTwinService
from .models import (
    EventHook,
    FaultRule,
    LedgerImport,
    LicenseEntitlement,
    PurviewAuditQuery,
    WebhookDelivery,
    WebhookReceiver,
    WorkflowRun,
)
from .okta import OktaTwinService, event_hook_to_okta, group_to_okta
from .scenario import ScenarioNotFoundError, ScenarioService
from .schemas import (
    FaultCreate,
    GraphQLRequest,
    OktaEventEmit,
    OktaEventHookCreate,
    PermitRequest,
    PurviewAuditQueryCreate,
    ScenarioActivationRequest,
    TicketCreate,
    TicketNoteCreate,
    TicketUpdate,
    WebhookResponsePlanUpdate,
    WorkflowRunRequest,
    WorkflowSimulationRequest,
)
from .security import require_mutation_auth
from .workflow import LicenseCapacitySentinel, public_workflow_error, public_workflow_result


def get_session(request: Request) -> Generator[Session, None, None]:
    with request.app.state.db.session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
MutationAuth = Depends(require_mutation_auth)

okta_router = APIRouter(prefix="/api/v1", tags=["Okta Twin"])
fresh_router = APIRouter(prefix="/api/v2", tags=["Freshservice Twin"])
graph_router = APIRouter(prefix="/v1.0", tags=["Microsoft Graph Twin"])
cato_router = APIRouter(tags=["Cato GraphQL Twin"])
lab_router = APIRouter(prefix="/lab", tags=["Lab Control"])
workflow_router = APIRouter(prefix="/workflows", tags=["Workflows"])
governance_router = APIRouter(prefix="/governance", tags=["Embedded Governance"])
compatibility_router = APIRouter(prefix="/compatibility", tags=["Compatibility"])


def _link_header(request: Request, next_cursor: str | None, limit: int) -> str | None:
    if not next_cursor:
        return None
    url = request.url.include_query_params(limit=limit, after=next_cursor)
    return f'<{url}>; rel="next"'


def _okta_rate_headers(response: Response, *, limit: int = 600, remaining: int = 599) -> None:
    response.headers["X-Rate-Limit-Limit"] = str(limit)
    response.headers["X-Rate-Limit-Remaining"] = str(remaining)
    response.headers["X-Rate-Limit-Reset"] = "1785542460"


# ---------------------------------------------------------------------------
# Okta public-spec compatibility API
# ---------------------------------------------------------------------------


@okta_router.get("/users")
def list_users(
    request: Request,
    response: Response,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 200,
    after: str | None = None,
    q: str | None = None,
):
    page = OktaTwinService(session).list_users(limit=limit, after=after, q=q)
    link = _link_header(request, page.next_cursor, limit)
    if link:
        response.headers["Link"] = link
    response.headers["X-ATL-Total-Count"] = str(page.total)
    _okta_rate_headers(response)
    return page.items


@okta_router.get("/users/{user_id}")
def get_user(user_id: str, session: SessionDep):
    user = OktaTwinService(session).get_user(user_id)
    if not user:
        raise ProviderHTTPError(404, "Not found: Resource not found: user")
    return user


@okta_router.get("/groups")
def list_groups(
    request: Request,
    response: Response,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 200,
    after: str | None = None,
):
    page = OktaTwinService(session).list_groups(limit=limit, after=after)
    link = _link_header(request, page.next_cursor, limit)
    if link:
        response.headers["Link"] = link
    _okta_rate_headers(response)
    return page.items


@okta_router.get("/groups/{group_ref}")
def get_group(group_ref: str, session: SessionDep):
    group = OktaTwinService(session).get_group(group_ref)
    if not group:
        raise ProviderHTTPError(404, "Not found: Resource not found: group")
    return group_to_okta(group)


@okta_router.get("/groups/{group_ref}/users")
def list_group_users(
    group_ref: str,
    request: Request,
    response: Response,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 200,
    after: str | None = None,
):
    page = OktaTwinService(session).list_group_users(group_ref=group_ref, limit=limit, after=after)
    link = _link_header(request, page.next_cursor, limit)
    if link:
        response.headers["Link"] = link
    _okta_rate_headers(response)
    response.headers["X-ATL-Page-Number"] = str(page.page_number)
    response.headers["X-ATL-Total"] = str(page.total)
    return page.items


@okta_router.get("/apps")
def list_apps(response: Response, session: SessionDep):
    _okta_rate_headers(response)
    return OktaTwinService(session).list_apps()


@okta_router.get("/apps/{app_ref}")
def get_app(app_ref: str, response: Response, session: SessionDep):
    app = OktaTwinService(session).get_app(app_ref)
    if not app:
        raise ProviderHTTPError(404, "Not found: Resource not found: application")
    _okta_rate_headers(response)
    return app


@okta_router.get("/logs")
def list_logs(response: Response, session: SessionDep, limit: int = 100):
    _okta_rate_headers(response)
    return OktaTwinService(session).list_logs(limit=min(max(limit, 1), 1000))


@okta_router.get("/eventHooks")
def list_event_hooks(response: Response, session: SessionDep):
    _okta_rate_headers(response)
    return OktaTwinService(session).list_event_hooks()


@okta_router.post("/eventHooks", dependencies=[MutationAuth], status_code=201)
def create_event_hook(payload: OktaEventHookCreate, response: Response, session: SessionDep):
    hook = OktaTwinService(session).create_event_hook(payload.model_dump())
    _okta_rate_headers(response)
    return event_hook_to_okta(hook)


@okta_router.get("/eventHooks/{hook_id}")
def get_event_hook(hook_id: str, response: Response, session: SessionDep):
    hook = OktaTwinService(session).get_event_hook(hook_id)
    if not hook:
        raise ProviderHTTPError(404, "Not found: Resource not found: event hook")
    _okta_rate_headers(response)
    return event_hook_to_okta(hook)


@okta_router.post("/eventHooks/{hook_id}/lifecycle/verify", dependencies=[MutationAuth])
def verify_event_hook(hook_id: str, response: Response, session: SessionDep):
    service = OktaTwinService(session)
    hook = service.get_event_hook(hook_id)
    if not hook:
        raise ProviderHTTPError(404, "Not found: Resource not found: event hook")
    _okta_rate_headers(response)
    return event_hook_to_okta(service.verify_event_hook(hook))


@okta_router.post("/eventHooks/{hook_id}/lifecycle/activate", dependencies=[MutationAuth])
def activate_event_hook(hook_id: str, session: SessionDep):
    service = OktaTwinService(session)
    hook = service.get_event_hook(hook_id)
    if not hook:
        raise ProviderHTTPError(404, "Not found: Resource not found: event hook")
    return event_hook_to_okta(service.set_event_hook_status(hook, "ACTIVE"))


@okta_router.post("/eventHooks/{hook_id}/lifecycle/deactivate", dependencies=[MutationAuth])
def deactivate_event_hook(hook_id: str, session: SessionDep):
    service = OktaTwinService(session)
    hook = service.get_event_hook(hook_id)
    if not hook:
        raise ProviderHTTPError(404, "Not found: Resource not found: event hook")
    return event_hook_to_okta(service.set_event_hook_status(hook, "INACTIVE"))


@okta_router.delete("/eventHooks/{hook_id}", dependencies=[MutationAuth], status_code=204)
def delete_event_hook(hook_id: str, session: SessionDep):
    hook = session.get(EventHook, hook_id)
    if not hook:
        raise ProviderHTTPError(404, "Not found: Resource not found: event hook")
    session.delete(hook)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Freshservice public-spec compatibility API
# ---------------------------------------------------------------------------


@fresh_router.get("/tickets")
def list_tickets(
    request: Request,
    response: Response,
    session: SessionDep,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
):
    result = FreshserviceTwinService(session).list_tickets(page=page, per_page=per_page)
    next_page = page + 1 if page * per_page < result.total else None
    if next_page:
        response.headers["Link"] = f'<{request.url.include_query_params(page=next_page, per_page=per_page)}>; rel="next"'
    response.headers["X-ATL-Total-Count"] = str(result.total)
    return {"tickets": [ticket_to_freshservice(ticket) for ticket in result.items]}


@fresh_router.post("/tickets", dependencies=[MutationAuth], status_code=201)
def create_ticket(payload: TicketCreate, session: SessionDep):
    service = FreshserviceTwinService(session)
    if payload.dedupe_key and service.find_by_dedupe(payload.dedupe_key):
        raise ProviderHTTPError(409, "A ticket with this Nexus dedupe key already exists")
    ticket = service.create_ticket(payload.model_dump())
    return {"ticket": ticket_to_freshservice(ticket, include_notes=True)}


@fresh_router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, session: SessionDep):
    ticket = FreshserviceTwinService(session).get_ticket(ticket_id)
    if not ticket:
        raise ProviderHTTPError(404, "Ticket not found")
    return {"ticket": ticket_to_freshservice(ticket, include_notes=True)}


@fresh_router.put("/tickets/{ticket_id}", dependencies=[MutationAuth])
def update_ticket(ticket_id: int, payload: TicketUpdate, session: SessionDep):
    service = FreshserviceTwinService(session)
    ticket = service.get_ticket(ticket_id)
    if not ticket:
        raise ProviderHTTPError(404, "Ticket not found")
    service.update_ticket(ticket, payload.model_dump(exclude_none=True))
    return {"ticket": ticket_to_freshservice(ticket, include_notes=True)}


@fresh_router.post("/tickets/{ticket_id}/notes", dependencies=[MutationAuth], status_code=201)
@fresh_router.post("/tickets/{ticket_id}/conversations", dependencies=[MutationAuth], status_code=201)
def add_note(ticket_id: int, payload: TicketNoteCreate, session: SessionDep):
    service = FreshserviceTwinService(session)
    ticket = service.get_ticket(ticket_id)
    if not ticket:
        raise ProviderHTTPError(404, "Ticket not found")
    note = service.add_note(ticket, payload.body, payload.private)
    return {
        "conversation": {
            "id": note.id,
            "body": note.body,
            "body_text": note.body,
            "private": note.private,
            "incoming": False,
            "created_at": note.created_at.isoformat(),
        }
    }


# ---------------------------------------------------------------------------
# Microsoft Graph public-spec compatibility subset
# ---------------------------------------------------------------------------


@graph_router.get("/users")
def graph_users(
    request: Request,
    session: SessionDep,
    top: int = Query(default=100, alias="$top", ge=1, le=999),
    skiptoken: str | None = Query(default=None, alias="$skiptoken"),
    search: str | None = Query(default=None, alias="$search"),
    count: bool = Query(default=False, alias="$count"),
):
    return MicrosoftTwinService(session).list_users(
        top=top,
        skiptoken=skiptoken,
        base_url=str(request.url).split("?", 1)[0],
        search=search,
        include_count=count,
    )


@graph_router.get("/groups")
def graph_groups(
    request: Request,
    session: SessionDep,
    top: int = Query(default=100, alias="$top", ge=1, le=999),
    skiptoken: str | None = Query(default=None, alias="$skiptoken"),
):
    return MicrosoftTwinService(session).list_groups(
        top=top, skiptoken=skiptoken, base_url=str(request.url).split("?", 1)[0]
    )


@graph_router.get("/subscribedSkus")
def graph_skus(session: SessionDep):
    return MicrosoftTwinService(session).list_skus()


@graph_router.get("/deviceManagement/managedDevices")
def graph_devices(
    request: Request,
    session: SessionDep,
    top: int = Query(default=100, alias="$top", ge=1, le=999),
    skiptoken: str | None = Query(default=None, alias="$skiptoken"),
):
    return MicrosoftTwinService(session).list_devices(
        top=top, skiptoken=skiptoken, base_url=str(request.url).split("?", 1)[0]
    )


@graph_router.get("/auditLogs/signIns")
def graph_signins(
    request: Request,
    session: SessionDep,
    top: int = Query(default=100, alias="$top", ge=1, le=999),
    skiptoken: str | None = Query(default=None, alias="$skiptoken"),
):
    return MicrosoftTwinService(session).list_signins(
        top=top, skiptoken=skiptoken, base_url=str(request.url).split("?", 1)[0]
    )


@graph_router.get("/auditLogs/directoryAudits")
def graph_directory_audits(session: SessionDep):
    return MicrosoftTwinService(session).list_directory_audits()


@graph_router.get("/admin/serviceAnnouncement/healthOverviews")
def graph_service_health(session: SessionDep):
    return MicrosoftTwinService(session).list_service_health()


@graph_router.get("/admin/serviceAnnouncement/messages")
def graph_message_center(session: SessionDep):
    return MicrosoftTwinService(session).list_message_center()


@graph_router.post("/security/auditLog/queries", dependencies=[MutationAuth], status_code=201)
def create_purview_query(payload: PurviewAuditQueryCreate, session: SessionDep):
    service = MicrosoftTwinService(session)
    return service.audit_query_to_graph(service.create_audit_query(payload.model_dump()))


@graph_router.get("/security/auditLog/queries/{query_id}")
def get_purview_query(query_id: str, session: SessionDep):
    service = MicrosoftTwinService(session)
    query = service.get_audit_query(query_id)
    if not query:
        raise ProviderHTTPError(404, "Resource not found")
    return service.audit_query_to_graph(query)


@graph_router.get("/security/auditLog/queries/{query_id}/records")
def get_purview_records(
    query_id: str,
    request: Request,
    session: SessionDep,
    top: int = Query(default=100, alias="$top", ge=1, le=999),
    skiptoken: str | None = Query(default=None, alias="$skiptoken"),
):
    service = MicrosoftTwinService(session)
    query = session.get(PurviewAuditQuery, query_id)
    if not query:
        raise ProviderHTTPError(404, "Resource not found")
    if query.status != "succeeded":
        raise ProviderHTTPError(409, "Audit search is not complete")
    return service.list_audit_records(
        query=query,
        top=top,
        skiptoken=skiptoken,
        base_url=str(request.url).split("?", 1)[0],
    )


# ---------------------------------------------------------------------------
# Cato GraphQL public-spec compatibility subset
# ---------------------------------------------------------------------------


@cato_router.post("/api/v1/graphql2")
def cato_graphql(payload: GraphQLRequest, response: Response, session: SessionDep):
    body, operation = CatoTwinService(session).execute(payload.query, payload.variables)
    limit, window = CatoTwinService.rate_limit(operation)
    response.headers["X-ATL-Rate-Limit-Limit"] = str(limit)
    response.headers["X-ATL-Rate-Limit-Window-Seconds"] = str(window)
    response.headers["X-ATL-Rate-Limit-Remaining"] = str(max(limit - 1, 0))
    return body


# ---------------------------------------------------------------------------
# Lab control, behavior simulation, and evidence
# ---------------------------------------------------------------------------


@lab_router.get("/state")
def state(request: Request, session: SessionDep):
    result = ScenarioService.state_summary(session)
    result["compatibility"] = {
        "mode": request.app.state.settings.compatibility_mode,
        "target_level": request.app.state.settings.public_spec_level,
        "live_conformance_required": request.app.state.settings.live_conformance_required,
        "live_tenant_verified": False,
    }
    return result


@lab_router.get("/scenarios")
def scenarios(request: Request):
    return {"scenarios": ScenarioService(request.app.state.settings.scenario_dir).list()}


@lab_router.post("/scenarios/{name}/activate", dependencies=[MutationAuth])
def activate_scenario(
    name: str,
    payload: ScenarioActivationRequest,
    request: Request,
    session: SessionDep,
):
    service = ScenarioService(request.app.state.settings.scenario_dir)
    current_name = service.current_name(session)
    if payload.expected_current_scenario != current_name:
        raise HTTPException(
            409,
            "current scenario changed; reload state and confirm the destructive reset again",
        )
    try:
        run = service.activate(session, name, force=True)
    except ScenarioNotFoundError:
        raise HTTPException(404, "scenario not found") from None
    return {"scenario_run_id": run.id, "scenario": run.scenario_name, "summary": run.summary}


@lab_router.post("/reset", dependencies=[MutationAuth])
def reset_lab(payload: ScenarioActivationRequest, request: Request, session: SessionDep):
    name = request.app.state.settings.auto_seed_scenario
    service = ScenarioService(request.app.state.settings.scenario_dir)
    current_name = service.current_name(session)
    if payload.expected_current_scenario != current_name:
        raise HTTPException(
            409,
            "current scenario changed; reload state and confirm the destructive reset again",
        )
    run = service.activate(session, name, force=True)
    return {"scenario_run_id": run.id, "scenario": name}


@lab_router.get("/faults")
def list_faults(session: SessionDep):
    faults = session.scalars(select(FaultRule).order_by(FaultRule.created_at)).all()
    return {
        "faults": [
            {
                "id": fault.id,
                "provider": fault.provider,
                "operation": fault.operation,
                "effect": fault.effect,
                "phase": fault.phase,
                "page_number": fault.page_number,
                "remaining_triggers": fault.remaining_triggers,
                "active": fault.active,
            }
            for fault in faults
        ]
    }


@lab_router.post("/faults", dependencies=[MutationAuth], status_code=201)
def create_fault(payload: FaultCreate, session: SessionDep):
    fault = FaultService.create(session, payload.model_dump())
    return {"fault_id": fault.id}


@lab_router.delete("/faults", dependencies=[MutationAuth])
def clear_faults(session: SessionDep):
    result = session.execute(delete(FaultRule))
    return {"deleted": result.rowcount or 0}


@lab_router.post("/license-ledger/import", dependencies=[MutationAuth])
def upload_ledger(session: SessionDep, file: UploadFile = File(...)):
    result = import_ledger(session, content=file.file.read(), filename=file.filename or "ledger.xlsx")
    return {
        "import_id": result.import_id,
        "status": result.status,
        "filename": result.filename,
        "sha256": result.sha256,
        "row_count": result.row_count,
        "errors": result.errors,
    }


@lab_router.get("/license-ledger")
def get_ledger(session: SessionDep):
    rows = session.scalars(
        select(LicenseEntitlement)
        .where(LicenseEntitlement.active.is_(True))
        .order_by(LicenseEntitlement.system_id)
    ).all()
    imports = session.scalars(
        select(LedgerImport).order_by(LedgerImport.imported_at.desc()).limit(10)
    ).all()
    return {
        "entitlements": [
            {
                "system_id": row.system_id,
                "okta_group": row.okta_group,
                "sku": row.sku,
                "purchased_quantity": row.purchased_quantity,
                "critical_threshold_percent": row.critical_threshold_percent,
                "source_hash": row.source_hash,
            }
            for row in rows
        ],
        "imports": [
            {
                "id": row.id,
                "filename": row.filename,
                "status": row.status,
                "row_count": row.row_count,
                "sha256": row.sha256,
                "errors": row.errors,
            }
            for row in imports
        ],
    }


@lab_router.get("/evidence")
def list_evidence(session: SessionDep):
    runs = session.scalars(select(WorkflowRun).order_by(WorkflowRun.started_at.desc()).limit(100)).all()
    return {
        "runs": [
            {
                "run_id": run.id,
                "status": run.status,
                "scenario": run.scenario_name,
                "evidence_path": run.evidence_path,
            }
            for run in runs
            if run.evidence_path
        ]
    }


@lab_router.get("/evidence/{run_id}/verify")
def verify_evidence(run_id: str, session: SessionDep):
    run = session.get(WorkflowRun, run_id)
    if not run or not run.evidence_path:
        raise HTTPException(404, "evidence not found")
    valid, errors = EvidenceService.verify(Path(run.evidence_path))
    return {"run_id": run_id, "valid": valid, "errors": errors}


@lab_router.post("/evaluate", dependencies=[MutationAuth])
def evaluate(request: Request, session: SessionDep):
    return EvaluationService(request.app.state.settings).evaluate_all(session)


@lab_router.post("/webhooks/okta/emit", dependencies=[MutationAuth])
def emit_okta_event(payload: OktaEventEmit, session: SessionDep):
    deliveries = OktaTwinService(session).emit_event(
        event_type=payload.event_type,
        entity_id=payload.entity_id,
        event_data=payload.event_data,
        duplicate_count=payload.duplicate_count,
    )
    return {"delivery_count": len(deliveries), "deliveries": deliveries}


@lab_router.get("/webhook-receivers")
def list_webhook_receivers(session: SessionDep):
    rows = session.scalars(select(WebhookReceiver).order_by(WebhookReceiver.provider, WebhookReceiver.name)).all()
    return {
        "receivers": [
            {
                "id": row.id,
                "provider": row.provider,
                "name": row.name,
                "url": row.url,
                "response_plan": row.response_plan,
                "default_status_code": row.default_status_code,
                "default_delay_ms": row.default_delay_ms,
                "received_count": row.received_count,
            }
            for row in rows
        ]
    }


@lab_router.put("/webhook-receivers/{receiver_id}", dependencies=[MutationAuth])
def update_webhook_receiver(
    receiver_id: str, payload: WebhookResponsePlanUpdate, session: SessionDep
):
    receiver = session.get(WebhookReceiver, receiver_id)
    if not receiver:
        raise HTTPException(404, "receiver not found")
    receiver.response_plan = payload.response_plan
    if payload.default_status_code is not None:
        receiver.default_status_code = payload.default_status_code
    if payload.default_delay_ms is not None:
        receiver.default_delay_ms = payload.default_delay_ms
    session.flush()
    return {"id": receiver.id, "response_plan": receiver.response_plan}


@lab_router.get("/webhook-deliveries")
def list_webhook_deliveries(session: SessionDep, provider: str | None = None):
    return {"deliveries": FreshserviceTwinService(session).list_deliveries(provider=provider)}


@lab_router.get("/freshservice/workflows")
def list_freshservice_workflows(session: SessionDep):
    return {"workflows": FreshserviceTwinService(session).list_workflows()}


@lab_router.post("/freshservice/workflows/{workflow_id}/simulate", dependencies=[MutationAuth])
def simulate_freshservice_workflow(
    workflow_id: str, payload: WorkflowSimulationRequest, session: SessionDep
):
    try:
        deliveries = FreshserviceTwinService(session).simulate_workflow(
            workflow_id, payload.event_data
        )
    except KeyError:
        raise HTTPException(404, "workflow not found") from None
    return {"delivery_count": len(deliveries), "deliveries": deliveries}


# ---------------------------------------------------------------------------
# Public-spec compatibility reports
# ---------------------------------------------------------------------------


@compatibility_router.get("/manifest")
def compatibility_manifest(request: Request):
    return CompatibilityCatalog(request.app.state.settings.contract_dir).surface_manifest()


@compatibility_router.get("/s4")
def compatibility_s4(request: Request):
    return CompatibilityCatalog(request.app.state.settings.contract_dir).evaluate_s4()


@compatibility_router.get("/{provider}/known-gaps")
def known_gaps(provider: str, request: Request):
    root = request.app.state.settings.contract_dir.parent
    path = root / "docs" / "compatibility" / f"{provider}-known-gaps.md"
    if not path.is_file():
        raise HTTPException(404, "known gaps not found")
    return {"provider": provider, "markdown": path.read_text(encoding="utf-8")}


# ---------------------------------------------------------------------------
# Nexus workflow and embedded permit API
# ---------------------------------------------------------------------------


@workflow_router.post("/license-capacity-sentinel/run", dependencies=[MutationAuth])
def run_sentinel(payload: WorkflowRunRequest, request: Request, session: SessionDep):
    scenario = ScenarioService(request.app.state.settings.scenario_dir).current_name(session)
    run = LicenseCapacitySentinel(session, request.app.state.settings).run(
        triggered_by=payload.triggered_by,
        scenario_name=scenario,
    )
    return {
        "run_id": run.id,
        "status": run.status,
        "retry_count": run.retry_count,
        "result": public_workflow_result(session, run),
        "error": public_workflow_error(run),
        "evidence_path": run.evidence_path,
    }


@workflow_router.get("/license-capacity-sentinel/runs")
def list_runs(session: SessionDep):
    runs = session.scalars(
        select(WorkflowRun)
        .where(WorkflowRun.workflow == "license-capacity-sentinel")
        .order_by(WorkflowRun.started_at.desc())
        .limit(100)
    ).all()
    return {
        "runs": [
            {
                "run_id": run.id,
                "status": run.status,
                "scenario_name": run.scenario_name,
                "retry_count": run.retry_count,
                "started_at": run.started_at,
                "completed_at": run.completed_at,
                "result": public_workflow_result(session, run),
                "error": public_workflow_error(run),
                "evidence_path": run.evidence_path,
            }
            for run in runs
        ]
    }


@governance_router.post("/permits", dependencies=[MutationAuth])
def issue_permit(payload: PermitRequest, request: Request):
    return request.app.state.permit_store.issue(payload)

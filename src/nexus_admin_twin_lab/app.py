from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import select
from starlette.responses import Response

from .api import (
    cato_router,
    compatibility_router,
    fresh_router,
    governance_router,
    graph_router,
    lab_router,
    okta_router,
    workflow_router,
)
from .db import Database
from .faults import (
    ProviderHTTPError,
    ProviderInvalidJSONError,
    ProviderResponseLostError,
    ProviderTimeoutError,
)
from .models import LabState
from .scenario import ScenarioService
from .security import PermitStore
from .settings import Settings, get_settings

REQUEST_COUNT = Counter("atl_http_requests_total", "HTTP requests", ["method", "path", "status"])
REQUEST_LATENCY = Histogram("atl_http_request_duration_seconds", "HTTP request latency", ["path"])
NO_STORE_UI_ROUTES = frozenset(
    {
        "/ui",
        "/okta-admin",
        "/freshservice",
        "/m365-admin",
        "/entra-admin",
        "/intune-admin",
        "/purview",
        "/cato",
    }
)


def _is_no_store_ui_path(path: str) -> bool:
    return path in NO_STORE_UI_ROUTES or path.startswith("/assets/")


def _provider_for_path(path: str) -> str:
    if path == "/api/v1/graphql2":
        return "cato"
    if path.startswith("/api/v1/"):
        return "okta"
    if path.startswith("/api/v2/"):
        return "freshservice"
    if path.startswith("/v1.0/"):
        return "microsoft"
    return "lab"


def _provider_error(
    *, provider: str, status_code: int, message: str, retry_after: float | None = None
) -> JSONResponse:
    headers: dict[str, str] = {}
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    if provider == "okta":
        code_map = {
            400: "E0000001",
            401: "E0000004",
            403: "E0000006",
            404: "E0000007",
            422: "E0000001",
            429: "E0000047",
        }
        code = code_map.get(status_code, "E0000009")
        if status_code == 429:
            headers.update(
                {
                    "X-Rate-Limit-Limit": "600",
                    "X-Rate-Limit-Remaining": "0",
                    "X-Rate-Limit-Reset": "1785542460",
                }
            )
        return JSONResponse(
            status_code=status_code,
            headers=headers,
            content={
                "errorCode": code,
                "errorSummary": message,
                "errorLink": code,
                "errorId": f"oae-{uuid4()}",
                "errorCauses": [],
            },
        )
    if provider == "freshservice":
        return JSONResponse(
            status_code=status_code,
            headers=headers,
            content={
                "description": message,
                "errors": [{"field": None, "message": message, "code": f"fs_{status_code}"}],
            },
        )
    if provider == "microsoft":
        code_map = {
            400: "Request_BadRequest",
            401: "InvalidAuthenticationToken",
            403: "Authorization_RequestDenied",
            404: "Request_ResourceNotFound",
            409: "Request_Conflict",
            422: "Request_BadRequest",
            429: "TooManyRequests",
        }
        return JSONResponse(
            status_code=status_code,
            headers=headers,
            content={
                "error": {
                    "code": code_map.get(status_code, "UnknownError"),
                    "message": message,
                    "innerError": {
                        "date": datetime.now(timezone.utc).isoformat(),
                        "request-id": str(uuid4()),
                        "client-request-id": str(uuid4()),
                    },
                }
            },
        )
    if provider == "cato":
        return JSONResponse(
            status_code=status_code,
            headers=headers,
            content={
                "errors": [
                    {
                        "message": message,
                        "extensions": {"code": "GRAPHQL_VALIDATION_FAILED"},
                    }
                ]
            },
        )
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content={"errorCode": "ATL_PROVIDER_ERROR", "errorSummary": message},
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    settings.ensure_directories()
    db = Database(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.auto_seed:
            with db.session() as session:
                current = session.get(LabState, "current_scenario")
                if current is None:
                    ScenarioService(settings.scenario_dir).activate(
                        session, settings.auto_seed_scenario, force=True
                    )
        try:
            yield
        finally:
            db.engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Self-contained, public-spec-derived Simulation Plane for Nexus admin automation. "
            "No live vendor tenant is required or asserted."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = db
    app.state.permit_store = PermitStore()

    @app.middleware("http")
    async def correlation_and_metrics(request: Request, call_next):
        no_store_ui = _is_no_store_ui_path(request.url.path)
        if no_store_ui:
            request.scope["headers"] = [
                (name, value)
                for name, value in request.scope["headers"]
                if name.lower() not in {b"if-none-match", b"if-modified-since"}
            ]
        correlation_id = request.headers.get("X-Correlation-ID") or f"corr-{uuid4()}"
        request.state.correlation_id = correlation_id
        started_at = perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        path = getattr(route, "path", "__unmatched__")
        REQUEST_LATENCY.labels(path=path).observe(perf_counter() - started_at)
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-ATL-Environment"] = settings.environment
        response.headers["X-ATL-Compatibility-Mode"] = settings.compatibility_mode
        response.headers["X-ATL-Public-Spec-Level"] = settings.public_spec_level
        response.headers["X-ATL-Live-Tenant-Verified"] = "false"
        if no_store_ui:
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            for header in ("ETag", "Last-Modified"):
                if header in response.headers:
                    del response.headers[header]
        REQUEST_COUNT.labels(method=request.method, path=path, status=str(response.status_code)).inc()
        return response

    @app.exception_handler(RequestValidationError)
    async def request_validation_error(request: Request, exc: RequestValidationError):
        provider = _provider_for_path(request.url.path)
        if provider == "lab":
            return JSONResponse(
                status_code=422,
                content=jsonable_encoder({"detail": exc.errors()}),
            )
        messages = []
        for error in exc.errors():
            location = ".".join(
                str(part) for part in error.get("loc", ()) if part not in {"body", "query"}
            )
            message = str(error.get("msg", "request validation failed"))
            messages.append(f"{location}: {message}" if location else message)
        return _provider_error(
            provider=provider,
            status_code=422,
            message="; ".join(messages) or "request validation failed",
        )

    @app.exception_handler(ProviderHTTPError)
    async def provider_http_error(request: Request, exc: ProviderHTTPError):
        return _provider_error(
            provider=_provider_for_path(request.url.path),
            status_code=exc.status_code,
            message=str(exc),
            retry_after=exc.retry_after_seconds,
        )

    @app.exception_handler(ProviderTimeoutError)
    async def provider_timeout(request: Request, exc: ProviderTimeoutError):
        return _provider_error(
            provider=_provider_for_path(request.url.path), status_code=504, message=str(exc)
        )

    @app.exception_handler(ProviderResponseLostError)
    async def provider_response_lost(request: Request, exc: ProviderResponseLostError):
        return _provider_error(
            provider=_provider_for_path(request.url.path), status_code=502, message=str(exc)
        )

    @app.exception_handler(ProviderInvalidJSONError)
    async def provider_invalid_json(request: Request, exc: ProviderInvalidJSONError):
        return _provider_error(
            provider=_provider_for_path(request.url.path), status_code=502, message=str(exc)
        )

    app.include_router(okta_router)
    app.include_router(fresh_router)
    app.include_router(graph_router)
    app.include_router(cato_router)
    app.include_router(lab_router)
    app.include_router(workflow_router)
    app.include_router(governance_router)
    app.include_router(compatibility_router)
    app.mount("/assets", StaticFiles(directory=settings.static_dir), name="assets")
    app.mount("/contracts", StaticFiles(directory=settings.contract_dir), name="contracts")

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/ui")

    @app.get("/ui", include_in_schema=False)
    def ui():
        return Response(
            (settings.static_dir / "index.html").read_text(encoding="utf-8"),
            media_type="text/html",
        )

    def vendor_page(surface: str) -> Response:
        html = (settings.static_dir / "vendor.html").read_text(encoding="utf-8")
        return Response(html.replace("__SURFACE__", surface), media_type="text/html")

    @app.get("/okta-admin", include_in_schema=False)
    def okta_admin():
        return vendor_page("okta")

    @app.get("/freshservice", include_in_schema=False)
    def freshservice_admin():
        return vendor_page("freshservice")

    @app.get("/m365-admin", include_in_schema=False)
    def m365_admin():
        return vendor_page("m365")

    @app.get("/entra-admin", include_in_schema=False)
    def entra_admin():
        return vendor_page("entra")

    @app.get("/intune-admin", include_in_schema=False)
    def intune_admin():
        return vendor_page("intune")

    @app.get("/purview", include_in_schema=False)
    def purview_admin():
        return vendor_page("purview")

    @app.get("/cato", include_in_schema=False)
    def cato_admin():
        return vendor_page("cato")

    @app.get("/healthz", tags=["Platform"])
    def healthz():
        return {
            "status": "ok",
            "version": settings.app_version,
            "environment": settings.environment,
            "compatibility_mode": settings.compatibility_mode,
            "target_level": settings.public_spec_level,
            "live_tenant_verified": False,
        }

    @app.get("/readyz", tags=["Platform"])
    def readyz():
        with db.session() as session:
            session.execute(select(1))
        return {"status": "ready"}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app

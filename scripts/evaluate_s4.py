from __future__ import annotations

import argparse
import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from fastapi.testclient import TestClient

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.settings import Settings

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts" / "compatibility")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    checks: list[dict[str, Any]] = []

    def check(check_id: str, actual: Any, expected: Any, predicate: Callable[[Any], bool] | None = None) -> None:
        passed = predicate(actual) if predicate else actual == expected
        checks.append({"id": check_id, "passed": bool(passed), "actual": actual, "expected": expected})

    with tempfile.TemporaryDirectory(prefix="atl-s4-") as temp:
        data_dir = Path(temp)
        settings = Settings(
            environment="s4-evaluation",
            app_version="0.5.0",
            database_url=f"sqlite:///{data_dir / 'lab.db'}",
            data_dir=data_dir,
            evidence_dir=data_dir / "evidence",
            scenario_dir=ROOT / "scenarios",
            contract_dir=ROOT / "contracts",
            compatibility_mode="public-spec",
            live_conformance_required=False,
            public_spec_level="S4",
            auto_seed=True,
            retry_base_seconds=0,
        )
        application = create_app(settings)
        application.state.db.create_all()
        with TestClient(application) as client:
            health = client.get("/healthz").json()
            check("mode.public-spec", health["compatibility_mode"], "public-spec")
            check("mode.live-tenant-false", health["live_tenant_verified"], False)
            check("mode.target-S4", health["target_level"], "S4")

            s4 = client.get("/compatibility/s4").json()
            check("corpus.S4", s4["passed"], True)
            check("corpus.sources", s4["source_count"], 20, lambda value: value >= 20)
            check("corpus.capabilities", s4["capability_count"], 6, lambda value: value >= 6)

            # Validation failures stay inside each provider's public wire envelope.
            validation_responses = {
                "okta": client.get("/api/v1/users", params={"limit": 201}),
                "freshservice": client.post("/api/v2/tickets", json={}),
                "microsoft": client.post("/v1.0/security/auditLog/queries", json={}),
                "cato": client.post("/api/v1/graphql2", json={}),
            }
            check(
                "wire.validation.okta",
                {
                    "status": validation_responses["okta"].status_code,
                    "envelope": validation_responses["okta"].json().get("errorCode"),
                },
                {"status": 422, "envelope": "E0000001"},
            )
            check(
                "wire.validation.freshservice",
                {
                    "status": validation_responses["freshservice"].status_code,
                    "envelope": validation_responses["freshservice"].json().get("errors", [{}])[
                        0
                    ].get("code"),
                },
                {"status": 422, "envelope": "fs_422"},
            )
            check(
                "wire.validation.microsoft",
                {
                    "status": validation_responses["microsoft"].status_code,
                    "envelope": validation_responses["microsoft"].json()
                    .get("error", {})
                    .get("code"),
                },
                {"status": 422, "envelope": "Request_BadRequest"},
            )
            check(
                "wire.validation.cato",
                {
                    "status": validation_responses["cato"].status_code,
                    "envelope": validation_responses["cato"].json().get("errors", [{}])[0]
                    .get("extensions", {})
                    .get("code"),
                },
                {"status": 422, "envelope": "GRAPHQL_VALIDATION_FAILED"},
            )

            # Okta wire behavior: Link pagination, vendor error envelope, rate-limit headers.
            first = client.get("/api/v1/groups/App_Cato/users", params={"limit": 200})
            check("okta.pagination.status", first.status_code, 200)
            check("okta.pagination.link", first.headers.get("Link"), 'rel="next"', lambda value: value and 'rel="next"' in value)
            check("okta.rate-limit.header", first.headers.get("X-Rate-Limit-Limit"), "600")
            client.post(
                "/lab/faults",
                json={
                    "provider": "okta",
                    "operation": "list_users",
                    "effect": "http_error",
                    "status_code": 429,
                    "retry_after_seconds": 30,
                },
            )
            rate_limited = client.get("/api/v1/users")
            check("okta.429.status", rate_limited.status_code, 429)
            check("okta.429.code", rate_limited.json()["errorCode"], "E0000047")
            check("okta.429.retry-after", rate_limited.headers.get("Retry-After"), "30.0")

            # Okta Event Hook: retry once on 5xx, no retry on 4xx, duplicates share event ID.
            okta_receiver = next(
                item for item in client.get("/lab/webhook-receivers").json()["receivers"] if item["provider"] == "okta"
            )
            client.put(
                f"/lab/webhook-receivers/{okta_receiver['id']}",
                json={"response_plan": [{"status_code": 503}, {"status_code": 204}]},
            )
            okta_retry = client.post(
                "/lab/webhooks/okta/emit",
                json={
                    "event_type": "group.user_membership.add",
                    "entity_id": "App_Cato",
                    "event_data": {"target": [{"id": "App_Cato", "type": "UserGroup"}]},
                },
            ).json()["deliveries"]
            check("okta.event-hook.retry-count", len(okta_retry), 2)
            check("okta.event-hook.retry-results", [x["status"] for x in okta_retry], ["failed", "succeeded"])
            check("okta.event-hook.timeout", okta_retry[0]["scheduled_offset_seconds"], 0)
            client.put(
                f"/lab/webhook-receivers/{okta_receiver['id']}",
                json={"response_plan": [{"status_code": 400}]},
            )
            okta_no_retry = client.post(
                "/lab/webhooks/okta/emit",
                json={"event_type": "group.user_membership.add", "entity_id": "App_Cato", "event_data": {}},
            ).json()["deliveries"]
            check("okta.event-hook.no-retry-4xx", len(okta_no_retry), 1)
            client.put(
                f"/lab/webhook-receivers/{okta_receiver['id']}",
                json={"response_plan": [], "default_status_code": 204, "default_delay_ms": 0},
            )
            duplicates = client.post(
                "/lab/webhooks/okta/emit",
                json={
                    "event_type": "group.user_membership.add",
                    "entity_id": "App_Cato",
                    "event_data": {},
                    "duplicate_count": 2,
                },
            ).json()["deliveries"]
            check("okta.event-hook.duplicate-count", len(duplicates), 2)
            check("okta.event-hook.same-event-id", len({x["event_id"] for x in duplicates}), 1)

            # Freshservice: page/per_page and exact published retry schedule.
            critical = client.post(
                "/lab/scenarios/license-critical/activate",
                json={
                    "confirmation": "reset-synthetic-state",
                    "expected_current_scenario": "license-normal",
                },
            )
            check("freshservice.scenario", critical.status_code, 200)
            client.post("/workflows/license-capacity-sentinel/run", json={"triggered_by": "s4-evaluation"})
            ticket_page = client.get("/api/v2/tickets", params={"page": 1, "per_page": 1})
            check("freshservice.pagination.status", ticket_page.status_code, 200)
            check("freshservice.ticket.numeric-status", ticket_page.json()["tickets"][0]["status"], 2)
            fresh_receiver = next(
                item for item in client.get("/lab/webhook-receivers").json()["receivers"] if item["provider"] == "freshservice"
            )
            client.put(
                f"/lab/webhook-receivers/{fresh_receiver['id']}",
                json={
                    "response_plan": [
                        {"status_code": 500},
                        {"effect": "timeout"},
                        {"status_code": 500},
                        {"status_code": 500},
                        {"status_code": 500},
                    ]
                },
            )
            workflow = client.get("/lab/freshservice/workflows").json()["workflows"][0]
            fs_attempts = client.post(
                f"/lab/freshservice/workflows/{workflow['id']}/simulate",
                json={"event_data": {"id": 1001, "priority": "high", "status": "open"}},
            ).json()["deliveries"]
            check("freshservice.webhook.attempt-count", len(fs_attempts), 5)
            check(
                "freshservice.webhook.retry-schedule",
                [x["scheduled_offset_seconds"] for x in fs_attempts],
                [0, 180, 300, 540, 1020],
            )
            check("freshservice.webhook.timeout-seconds", {x["timeout_seconds"] for x in fs_attempts}, {15})
            client.put(
                f"/lab/webhook-receivers/{fresh_receiver['id']}",
                json={"response_plan": [{"status_code": 302}]},
            )
            redirect_success = client.post(
                f"/lab/freshservice/workflows/{workflow['id']}/simulate",
                json={"event_data": {"id": 1002, "priority": "high", "status": "open"}},
            ).json()["deliveries"]
            check("freshservice.webhook.3xx-success", redirect_success[-1]["status"], "succeeded")

            # Microsoft Graph and separate portal surfaces.
            users = client.get("/v1.0/users", params={"$top": 10}).json()
            check("microsoft.odata.context", "@odata.context" in users, True)
            check("microsoft.odata.nextLink", "@odata.nextLink" in users, True)
            skus = client.get("/v1.0/subscribedSkus").json()["value"]
            check("microsoft.skus", len(skus), 3)
            devices = client.get("/v1.0/deviceManagement/managedDevices").json()["value"]
            check("microsoft.intune.devices", len(devices), 12)
            signins = client.get("/v1.0/auditLogs/signIns").json()["value"]
            check("microsoft.entra.risky-signins", sum(x["riskLevelAggregated"] != "none" for x in signins), 2)
            now = datetime.now(timezone.utc)
            query = client.post(
                "/v1.0/security/auditLog/queries",
                json={
                    "displayName": "S4 audit search",
                    "filterStartDateTime": (now - timedelta(days=180)).isoformat(),
                    "filterEndDateTime": (now + timedelta(minutes=1)).isoformat(),
                    "userPrincipalNameFilters": ["user00001@example.test"],
                    "operationFilters": [],
                    "recordTypeFilters": [],
                },
            ).json()
            first_poll = client.get(f"/v1.0/security/auditLog/queries/{query['id']}").json()
            second_poll = client.get(f"/v1.0/security/auditLog/queries/{query['id']}").json()
            records = client.get(f"/v1.0/security/auditLog/queries/{query['id']}/records").json()["value"]
            check("microsoft.purview.async-states", [query["status"], first_poll["status"], second_poll["status"]], ["notStarted", "running", "succeeded"])
            check("microsoft.purview.records", len(records), 1, lambda value: value > 0)

            # Cato GraphQL query set and synthetic topology states.
            for operation in ("accountSnapshot", "accountMetrics", "eventsFeed", "auditFeed"):
                response = client.post(
                    "/api/v1/graphql2",
                    json={"query": f"query {{ {operation} {{ __typename }} }}", "variables": {}},
                )
                check(f"cato.{operation}.status", response.status_code, 200)
                check(f"cato.{operation}.data", operation in response.json().get("data", {}), True)
            snapshot = client.post(
                "/api/v1/graphql2",
                json={"query": "query { accountSnapshot { sites { id name connectivityStatus } } }", "variables": {}},
            ).json()["data"]["accountSnapshot"]["sites"]
            check("cato.topology.states", {x["connectivityStatus"] for x in snapshot}, {"CONNECTED", "DEGRADED", "DISCONNECTED"})

            # All independent Admin Dashboard routes must render without a live tenant.
            surfaces = {
                "/okta-admin": "okta",
                "/freshservice": "freshservice",
                "/m365-admin": "m365",
                "/entra-admin": "entra",
                "/intune-admin": "intune",
                "/purview": "purview",
                "/cato": "cato",
            }
            for path, surface in surfaces.items():
                response = client.get(path)
                check(f"surface.status:{surface}", response.status_code, 200)
                check(f"surface.marker:{surface}", f'data-surface="{surface}"' in response.text, True)

    report = {
        "schema": "nexus.admin-twin.s4-runtime-evaluation/v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": "0.5.0",
        "target_level": "S4",
        "mode": "public-spec",
        "live_tenant_verified": False,
        "passed": all(item["passed"] for item in checks),
        "check_count": len(checks),
        "passed_count": sum(item["passed"] for item in checks),
        "failed_count": sum(not item["passed"] for item in checks),
        "checks": checks,
    }
    json_path = args.output_dir / "s4-runtime-evaluation.json"
    md_path = args.output_dir / "s4-runtime-evaluation.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=list) + "\n", encoding="utf-8")
    lines = [
        "# Nexus Admin Twin Lab S4 Runtime Evaluation",
        "",
        f"- Version: {report['version']}",
        f"- Mode: {report['mode']}",
        f"- Live tenant verified: {report['live_tenant_verified']}",
        f"- Overall: {'PASS' if report['passed'] else 'FAIL'}",
        f"- Checks: {report['passed_count']}/{report['check_count']} passed",
        "",
        "| Check | Result | Actual | Expected |",
        "|---|---|---|---|",
    ]
    for item in checks:
        lines.append(
            f"| `{item['id']}` | {'PASS' if item['passed'] else 'FAIL'} | "
            f"`{item['actual']}` | `{item['expected']}` |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"S4 RUNTIME EVALUATION: {'PASS' if report['passed'] else 'FAIL'}")
    print(f"- checks: {report['passed_count']}/{report['check_count']}")
    print(f"- report: {md_path}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

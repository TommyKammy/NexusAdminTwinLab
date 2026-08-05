from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _receiver(client: TestClient, provider: str) -> dict:
    return next(item for item in client.get("/lab/webhook-receivers").json()["receivers"] if item["provider"] == provider)


def test_public_spec_is_default_and_s4_corpus_passes(client: TestClient):
    health = client.get("/healthz").json()
    assert health["compatibility_mode"] == "public-spec"
    assert health["target_level"] == "S4"
    assert health["live_tenant_verified"] is False
    report = client.get("/compatibility/s4").json()
    assert report["passed"] is True
    assert report["source_count"] >= 20
    assert report["capability_count"] >= 6
    assert all(item["passed"] for item in report["checks"])


def test_okta_error_envelope_and_event_hook_behavior(client: TestClient):
    missing = client.get("/api/v1/users/not-present")
    assert missing.status_code == 404
    assert missing.json()["errorCode"] == "E0000007"
    assert missing.json()["errorCauses"] == []

    client.post(
        "/lab/faults",
        json={
            "provider": "okta",
            "operation": "list_users",
            "effect": "http_error",
            "status_code": 429,
            "retry_after_seconds": 30,
        },
    ).raise_for_status()
    limited = client.get("/api/v1/users")
    assert limited.status_code == 429
    assert limited.json()["errorCode"] == "E0000047"
    assert limited.headers["X-Rate-Limit-Remaining"] == "0"
    assert limited.headers["Retry-After"] == "30.0"

    invalid_limit = client.get("/api/v1/users", params={"limit": 201})
    assert invalid_limit.status_code == 422
    assert invalid_limit.json()["errorCode"] == "E0000001"
    assert "limit" in invalid_limit.json()["errorSummary"]

    receiver = _receiver(client, "okta")
    client.put(
        f"/lab/webhook-receivers/{receiver['id']}",
        json={"response_plan": [{"status_code": 503}, {"status_code": 204}]},
    ).raise_for_status()
    retry = client.post(
        "/lab/webhooks/okta/emit",
        json={"event_type": "group.user_membership.add", "entity_id": "App_Cato", "event_data": {}},
    ).json()["deliveries"]
    assert [item["status"] for item in retry] == ["failed", "succeeded"]
    assert [item["attempt"] for item in retry] == [1, 2]

    client.put(
        f"/lab/webhook-receivers/{receiver['id']}",
        json={"response_plan": [{"status_code": 400}]},
    ).raise_for_status()
    no_retry = client.post(
        "/lab/webhooks/okta/emit",
        json={"event_type": "group.user_membership.add", "entity_id": "App_Cato", "event_data": {}},
    ).json()["deliveries"]
    assert len(no_retry) == 1

    client.put(
        f"/lab/webhook-receivers/{receiver['id']}",
        json={"response_plan": [], "default_status_code": 204, "default_delay_ms": 0},
    ).raise_for_status()
    duplicates = client.post(
        "/lab/webhooks/okta/emit",
        json={
            "event_type": "group.user_membership.add",
            "entity_id": "App_Cato",
            "event_data": {},
            "duplicate_count": 2,
        },
    ).json()["deliveries"]
    assert len(duplicates) == 2
    assert len({item["event_id"] for item in duplicates}) == 1


def test_freshservice_public_retry_schedule_and_numeric_wire_contract(client: TestClient):
    client.post(
        "/lab/scenarios/license-critical/activate",
        json={
            "confirmation": "reset-synthetic-state",
            "expected_current_scenario": "license-normal",
        },
    ).raise_for_status()
    client.post(
        "/workflows/license-capacity-sentinel/run", json={"triggered_by": "pytest-s4"}
    ).raise_for_status()
    tickets = client.get("/api/v2/tickets", params={"page": 1, "per_page": 1})
    assert tickets.status_code == 200
    assert tickets.json()["tickets"][0]["status"] == 2
    assert tickets.json()["tickets"][0]["priority"] == 3

    receiver = _receiver(client, "freshservice")
    client.put(
        f"/lab/webhook-receivers/{receiver['id']}",
        json={
            "response_plan": [
                {"status_code": 500},
                {"effect": "timeout"},
                {"status_code": 500},
                {"status_code": 500},
                {"status_code": 500},
            ]
        },
    ).raise_for_status()
    workflow = client.get("/lab/freshservice/workflows").json()["workflows"][0]
    attempts = client.post(
        f"/lab/freshservice/workflows/{workflow['id']}/simulate",
        json={"event_data": {"id": 1001, "priority": "high", "status": "open"}},
    ).json()["deliveries"]
    assert len(attempts) == 5
    assert [item["scheduled_offset_seconds"] for item in attempts] == [0, 180, 300, 540, 1020]
    assert {item["timeout_seconds"] for item in attempts} == {15}

    client.put(
        f"/lab/webhook-receivers/{receiver['id']}",
        json={"response_plan": [{"status_code": 302}]},
    ).raise_for_status()
    redirected = client.post(
        f"/lab/freshservice/workflows/{workflow['id']}/simulate",
        json={"event_data": {"id": 1002, "priority": "high", "status": "open"}},
    ).json()["deliveries"]
    assert redirected == [
        {
            "id": redirected[0]["id"],
            "event_id": redirected[0]["event_id"],
            "attempt": 1,
            "scheduled_offset_seconds": 0,
            "timeout_seconds": 15,
            "status": "succeeded",
            "response_status": 302,
        }
    ]


def test_microsoft_graph_and_purview_async_contract(client: TestClient):
    users = client.get("/v1.0/users", params={"$top": 10}).json()
    assert len(users["value"]) == 10
    assert users["@odata.context"].endswith("#users")
    assert "@odata.nextLink" in users

    devices = client.get("/v1.0/deviceManagement/managedDevices").json()["value"]
    assert len(devices) == 12
    assert {item["complianceState"] for item in devices} == {"compliant", "noncompliant"}

    signins = client.get("/v1.0/auditLogs/signIns").json()["value"]
    assert sum(item["riskLevelAggregated"] != "none" for item in signins) == 2

    now = datetime.now(timezone.utc)
    query = client.post(
        "/v1.0/security/auditLog/queries",
        json={
            "displayName": "pytest S4 audit search",
            "filterStartDateTime": (now - timedelta(days=180)).isoformat(),
            "filterEndDateTime": (now + timedelta(minutes=1)).isoformat(),
            "userPrincipalNameFilters": ["user00001@example.test"],
            "operationFilters": [],
            "recordTypeFilters": [],
        },
    )
    assert query.status_code == 201
    query_id = query.json()["id"]
    assert query.json()["status"] == "notStarted"
    assert client.get(f"/v1.0/security/auditLog/queries/{query_id}").json()["status"] == "running"
    assert client.get(f"/v1.0/security/auditLog/queries/{query_id}").json()["status"] == "succeeded"
    records = client.get(f"/v1.0/security/auditLog/queries/{query_id}/records").json()["value"]
    assert records
    assert {item["userPrincipalName"] for item in records} == {"user00001@example.test"}


def test_cato_graphql_monitoring_subset(client: TestClient):
    operations = ["accountSnapshot", "accountMetrics", "eventsFeed", "auditFeed"]
    for operation in operations:
        response = client.post(
            "/api/v1/graphql2",
            json={"query": f"query {{ {operation} {{ __typename }} }}", "variables": {}},
        )
        assert response.status_code == 200
        assert operation in response.json()["data"]
        assert "X-ATL-Rate-Limit-Limit" in response.headers

    snapshot = client.post(
        "/api/v1/graphql2",
        json={"query": "query { accountSnapshot { sites { id name connectivityStatus } } }"},
    ).json()["data"]["accountSnapshot"]["sites"]
    assert {item["connectivityStatus"] for item in snapshot} == {
        "CONNECTED",
        "DEGRADED",
        "DISCONNECTED",
    }


def test_provider_validation_errors_preserve_wire_envelopes(client: TestClient):
    okta = client.get("/api/v1/users", params={"limit": 201})
    assert okta.status_code == 422
    assert okta.json()["errorCode"] == "E0000001"

    freshservice = client.post("/api/v2/tickets", json={})
    assert freshservice.status_code == 422
    assert freshservice.json()["errors"][0]["code"] == "fs_422"

    microsoft = client.post("/v1.0/security/auditLog/queries", json={})
    assert microsoft.status_code == 422
    assert microsoft.json()["error"]["code"] == "Request_BadRequest"

    cato = client.post("/api/v1/graphql2", json={})
    assert cato.status_code == 422
    assert cato.json()["errors"][0]["extensions"]["code"] == "GRAPHQL_VALIDATION_FAILED"


def test_all_vendor_admin_surface_routes_are_independent(client: TestClient):
    for path, marker in {
        "/okta-admin": "okta",
        "/freshservice": "freshservice",
        "/m365-admin": "m365",
        "/entra-admin": "entra",
        "/intune-admin": "intune",
        "/purview": "purview",
        "/cato": "cato",
    }.items():
        response = client.get(path)
        assert response.status_code == 200
        assert f'data-surface="{marker}"' in response.text
        assert "Public-spec S4 simulation" in response.text

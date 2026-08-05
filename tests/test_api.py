from __future__ import annotations

import io
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from openpyxl import Workbook

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.ledger import build_ledger_xlsx
from nexus_admin_twin_lab.settings import Settings


def _xlsx_without_required_column() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["SystemId", "OktaGroup", "SKU"])
    sheet.append(["cato", "App_Cato", "CATO_SDP_USER"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_health_state_and_okta_pagination(client: TestClient):
    assert client.get("/healthz").json()["status"] == "ok"
    response = client.post(
        "/lab/scenarios/license-critical/activate",
        json={
            "confirmation": "reset-synthetic-state",
            "expected_current_scenario": "license-normal",
        },
    )
    assert response.status_code == 200

    first = client.get("/api/v1/groups/App_Cato/users", params={"limit": 200})
    assert first.status_code == 200
    assert len(first.json()) == 200
    assert first.headers["X-ATL-Page-Number"] == "1"
    assert 'rel="next"' in first.headers["Link"]

    next_url = first.headers["Link"].split("<", 1)[1].split(">", 1)[0]
    second = client.get(next_url)
    assert second.status_code == 200
    assert len(second.json()) == 200
    assert second.headers["X-ATL-Page-Number"] == "2"

    metrics = client.get("/metrics").text
    assert 'path="/api/v1/groups/{group_ref}/users"' in metrics
    assert 'path="/api/v1/groups/App_Cato/users"' not in metrics


def test_okta_user_search_filtered_total_and_cursor(client: TestClient):
    exact = client.get("/api/v1/users", params={"limit": 25, "q": "UsEr00777"})
    assert exact.status_code == 200
    assert [item["profile"]["login"] for item in exact.json()] == ["user00777@example.test"]
    assert exact.headers["X-ATL-Total-Count"] == "1"
    assert "Link" not in exact.headers

    empty = client.get("/api/v1/users", params={"limit": 25, "q": "no-such-synthetic-user"})
    assert empty.status_code == 200
    assert empty.json() == []
    assert empty.headers["X-ATL-Total-Count"] == "0"
    assert "Link" not in empty.headers

    first = client.get("/api/v1/users", params={"limit": 25, "q": "USER00"})
    assert first.status_code == 200
    assert len(first.json()) == 25
    assert first.headers["X-ATL-Total-Count"] == "999"
    next_url = first.headers["Link"].split("<", 1)[1].split(">", 1)[0]
    next_query = parse_qs(urlparse(next_url).query)
    assert next_query["q"] == ["USER00"]
    assert next_query["limit"] == ["25"]
    assert next_query["after"]

    second = client.get(next_url)
    assert second.status_code == 200
    assert len(second.json()) == 25
    assert second.headers["X-ATL-Total-Count"] == "999"
    assert {item["id"] for item in first.json()}.isdisjoint(item["id"] for item in second.json())


def test_microsoft_user_search_count_and_next_link(client: TestClient):
    exact = client.get(
        "/v1.0/users",
        params={"$top": 25, "$search": '"UsEr00777"', "$count": "true"},
    )
    assert exact.status_code == 200
    assert exact.json()["@odata.count"] == 1
    assert [item["userPrincipalName"] for item in exact.json()["value"]] == ["user00777@example.test"]
    assert exact.json()["value"][0]["assignedLicenseDisplayNames"] == ["Microsoft 365 E3"]
    assert exact.json()["value"][0]["userType"] == "Member"
    assert exact.json()["value"][0]["onPremisesSyncEnabled"] is False
    assert "@odata.nextLink" not in exact.json()

    guest = client.get(
        "/v1.0/users",
        params={"$top": 25, "$search": '"user00750"', "$count": "true"},
    ).json()["value"][0]
    assert guest["userType"] == "Guest"
    assert guest["assignedLicenseDisplayNames"] == ["Microsoft 365 E3", "Microsoft Entra ID P1"]

    empty = client.get(
        "/v1.0/users",
        params={"$top": 25, "$search": '"no-such-synthetic-user"', "$count": "true"},
    )
    assert empty.status_code == 200
    assert empty.json()["value"] == []
    assert empty.json()["@odata.count"] == 0
    assert "@odata.nextLink" not in empty.json()

    first = client.get(
        "/v1.0/users",
        params={"$top": 25, "$search": '"USER00"', "$count": "true"},
    )
    assert first.status_code == 200
    assert len(first.json()["value"]) == 25
    assert first.json()["@odata.count"] == 999
    next_url = first.json()["@odata.nextLink"]
    next_query = parse_qs(urlparse(next_url).query)
    assert next_query["$search"] == ['"USER00"']
    assert next_query["$count"] == ["true"]
    assert next_query["$top"] == ["25"]
    assert next_query["$skiptoken"]

    second = client.get(next_url)
    assert second.status_code == 200
    assert second.json()["@odata.count"] == 999
    assert len(second.json()["value"]) == 25
    assert {item["id"] for item in first.json()["value"]}.isdisjoint(
        item["id"] for item in second.json()["value"]
    )


def test_workflow_and_evidence_api(client: TestClient):
    client.post(
        "/lab/scenarios/license-critical/activate",
        json={
            "confirmation": "reset-synthetic-state",
            "expected_current_scenario": "license-normal",
        },
    ).raise_for_status()
    run = client.post(
        "/workflows/license-capacity-sentinel/run", json={"triggered_by": "pytest-api"}
    )
    assert run.status_code == 200
    payload = run.json()
    assert payload["status"] == "succeeded"
    assert next(item for item in payload["result"]["systems"] if item["system_id"] == "cato")["severity"] == "critical"

    state_run = next(item for item in client.get("/lab/state").json()["runs"] if item["id"] == payload["run_id"])
    assert next(item for item in state_run["result"]["systems"] if item["system_id"] == "cato")["severity"] == "critical"
    assert state_run["completed_at"] is not None
    assert state_run["error"] is None

    listed_run = next(
        item
        for item in client.get("/workflows/license-capacity-sentinel/runs").json()["runs"]
        if item["run_id"] == payload["run_id"]
    )
    assert next(item for item in listed_run["result"]["systems"] if item["system_id"] == "cato")["severity"] == "critical"
    assert listed_run["error"] is None

    verify = client.get(f"/lab/evidence/{payload['run_id']}/verify")
    assert verify.status_code == 200
    assert verify.json() == {"run_id": payload["run_id"], "valid": True, "errors": []}
    tickets = client.get("/api/v2/tickets").json()["tickets"]
    assert len(tickets) == 1
    assert tickets[0]["custom_fields"]["nexus_dedupe_key"] == "license-capacity:cato"


def test_valid_and_invalid_ledger_import(client: TestClient):
    rows = [
        {
            "SystemId": "cato",
            "OktaGroup": "App_Cato",
            "SKU": "CATO_SDP_USER",
            "PurchasedQuantity": 510,
            "CriticalThresholdPercent": 5,
            "Owner": "IT Infrastructure",
            "LastConfirmedAt": "2026-08-01T00:00:00+09:00",
        },
        {
            "SystemId": "box",
            "OktaGroup": "App_Box",
            "SKU": "BOX_ENTERPRISE_USER",
            "PurchasedQuantity": 900,
            "CriticalThresholdPercent": 5,
            "Owner": "IT Infrastructure",
            "LastConfirmedAt": "2026-08-01T00:00:00+09:00",
        },
        {
            "SystemId": "zoom",
            "OktaGroup": "App_Zoom",
            "SKU": "ZOOM_WORKPLACE",
            "PurchasedQuantity": 1000,
            "CriticalThresholdPercent": 5,
            "Owner": "IT Infrastructure",
            "LastConfirmedAt": "2026-08-01T00:00:00+09:00",
        },
    ]
    valid = client.post(
        "/lab/license-ledger/import",
        files={"file": ("licenses.xlsx", build_ledger_xlsx(rows), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert valid.status_code == 200
    assert valid.json()["status"] == "succeeded"
    ledger = client.get("/lab/license-ledger").json()
    assert next(item for item in ledger["entitlements"] if item["system_id"] == "cato")["purchased_quantity"] == 510

    invalid = client.post(
        "/lab/license-ledger/import",
        files={"file": ("invalid.xlsx", _xlsx_without_required_column(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert invalid.status_code == 200
    assert invalid.json()["status"] == "failed"
    assert invalid.json()["errors"]
    ledger_after = client.get("/lab/license-ledger").json()
    assert next(item for item in ledger_after["entitlements"] if item["system_id"] == "cato")["purchased_quantity"] == 510


def test_api_key_protects_mutations(tmp_path):
    data_dir = tmp_path / "auth"
    scenario_dir = __import__("pathlib").Path(__file__).resolve().parents[1] / "scenarios"
    settings = Settings(
        environment="test",
        database_url=f"sqlite:///{data_dir / 'lab.db'}",
        data_dir=data_dir,
        evidence_dir=data_dir / "evidence",
        scenario_dir=scenario_dir,
        auth_mode="api-key",
        api_key="test-key",
        auto_seed=True,
    )
    application = create_app(settings)
    application.state.db.create_all()
    with TestClient(application) as secured:
        activation = {
            "confirmation": "reset-synthetic-state",
            "expected_current_scenario": "license-normal",
        }
        denied = secured.post("/lab/scenarios/license-critical/activate", json=activation)
        assert denied.status_code == 401
        allowed = secured.post(
            "/lab/scenarios/license-critical/activate",
            json=activation,
            headers={"X-Lab-API-Key": "test-key"},
        )
        assert allowed.status_code == 200


def test_destructive_scenario_api_requires_confirmation_and_current_state(client: TestClient):
    refused = client.post("/lab/scenarios/license-critical/activate", json={})
    assert refused.status_code == 422
    assert client.get("/lab/state").json()["scenario"]["name"] == "license-normal"

    accepted = client.post(
        "/lab/scenarios/license-critical/activate",
        json={
            "confirmation": "reset-synthetic-state",
            "expected_current_scenario": "license-normal",
        },
    )
    assert accepted.status_code == 200

    stale = client.post(
        "/lab/scenarios/license-normal/activate",
        json={
            "confirmation": "reset-synthetic-state",
            "expected_current_scenario": "license-normal",
        },
    )
    assert stale.status_code == 409
    assert client.get("/lab/state").json()["scenario"]["name"] == "license-critical"


def test_ui_and_assets_are_never_stored_by_clients(client: TestClient):
    for path in ("/ui", "/okta-admin", "/assets/app.js", "/assets/vendor.js", "/assets/vendor.css"):
        response = client.get(
            path,
            headers={
                "If-None-Match": '"stale-asset"',
                "If-Modified-Since": "Wed, 31 Dec 2099 23:59:59 GMT",
            },
        )
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "no-store"
        assert response.headers["Pragma"] == "no-cache"
        assert response.headers["Expires"] == "0"
        assert "ETag" not in response.headers
        assert "Last-Modified" not in response.headers

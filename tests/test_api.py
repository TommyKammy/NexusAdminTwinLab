from __future__ import annotations

import io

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
    response = client.post("/lab/scenarios/license-critical/activate", json={})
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


def test_workflow_and_evidence_api(client: TestClient):
    client.post("/lab/scenarios/license-critical/activate", json={}).raise_for_status()
    run = client.post(
        "/workflows/license-capacity-sentinel/run", json={"triggered_by": "pytest-api"}
    )
    assert run.status_code == 200
    payload = run.json()
    assert payload["status"] == "succeeded"
    assert next(item for item in payload["result"]["systems"] if item["system_id"] == "cato")["severity"] == "critical"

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
    with TestClient(create_app(settings)) as secured:
        denied = secured.post("/lab/scenarios/license-critical/activate", json={})
        assert denied.status_code == 401
        allowed = secured.post(
            "/lab/scenarios/license-critical/activate",
            json={},
            headers={"X-Lab-API-Key": "test-key"},
        )
        assert allowed.status_code == 200

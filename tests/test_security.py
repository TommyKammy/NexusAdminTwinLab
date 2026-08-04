from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from nexus_admin_twin_lab.schemas import PermitRequest
from nexus_admin_twin_lab.security import PermitStore


def test_permit_is_bound_to_environment_provider_operation_target_and_scenario():
    store = PermitStore()
    permit = store.issue(
        PermitRequest(
            provider="edge-device",
            operation="reboot",
            target_ids=["camera-001"],
            max_attempts=1,
            scenario_run_id="scenario-run-001",
        )
    )

    validated = store.validate(
        permit.permit_id,
        provider="edge-device",
        operation="reboot",
        target_id="camera-001",
        scenario_run_id="scenario-run-001",
    )
    assert validated.permit_id == permit.permit_id
    assert validated.scenario_run_id == "scenario-run-001"

    mismatch_cases = [
        {"provider": "okta", "operation": "reboot", "target_id": "camera-001"},
        {"provider": "edge-device", "operation": "shutdown", "target_id": "camera-001"},
        {"provider": "edge-device", "operation": "reboot", "target_id": "camera-999"},
        {
            "provider": "edge-device",
            "operation": "reboot",
            "target_id": "camera-001",
            "scenario_run_id": "scenario-run-999",
        },
    ]
    for case in mismatch_cases:
        with pytest.raises(HTTPException) as error:
            store.validate(permit.permit_id, **case)
        assert error.value.status_code == 403


def test_missing_and_expired_permits_are_rejected():
    store = PermitStore()
    with pytest.raises(HTTPException, match="permit not found"):
        store.validate("prm-missing", provider="edge-device", operation="reboot")

    permit = store.issue(PermitRequest(provider="edge-device", operation="reboot"))
    permit.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    with pytest.raises(HTTPException, match="permit expired"):
        store.validate(permit.permit_id, provider="edge-device", operation="reboot")

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from nexus_admin_twin_lab.app import create_app
from nexus_admin_twin_lab.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"

PROVIDERS: dict[str, dict[str, Any]] = {
    "okta": {
        "title": "Nexus Okta Admin Twin API",
        "output": "okta-twin.openapi.yaml",
        "prefixes": ["/api/v1/"],
        "source_ids": [
            "okta-event-hooks",
            "okta-rate-limits",
            "okta-api-errors",
            "okta-groups-api",
        ],
    },
    "freshservice": {
        "title": "Nexus Freshservice Admin Twin API",
        "output": "freshservice-twin.openapi.yaml",
        "prefixes": ["/api/v2/"],
        "source_ids": [
            "freshservice-api",
            "freshservice-webhooks",
            "freshservice-workflows",
        ],
    },
    "microsoft": {
        "title": "Nexus Microsoft Graph and Purview Admin Twin API",
        "output": "microsoft-graph-twin.openapi.yaml",
        "prefixes": ["/v1.0/"],
        "source_ids": [
            "microsoft-graph-metadata",
            "microsoft-purview-audit-query",
            "microsoft-purview-audit",
            "microsoft-entra-signins",
            "microsoft-intune-audit",
        ],
    },
    "lab-behavior": {
        "title": "Nexus Admin Twin Lab Behavior and Failure API",
        "output": "lab-behavior.openapi.yaml",
        "prefixes": ["/lab/", "/workflows/", "/compatibility/", "/governance/"],
        "source_ids": [
            "okta-event-hooks",
            "freshservice-webhooks",
        ],
    },
}


def _filtered_schema(full: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    prefixes = tuple(config["prefixes"])
    paths = {
        path: deepcopy(definition)
        for path, definition in full.get("paths", {}).items()
        if path.startswith(prefixes)
    }
    result: dict[str, Any] = {
        "openapi": full["openapi"],
        "info": {
            "title": config["title"],
            "version": "0.4.0",
            "description": (
                "Public-specification-derived contract for Nexus Admin Twin Lab. "
                "No live tenant or vendor sandbox was queried."
            ),
            "x-nexus-compatibility": {
                "mode": "public-spec",
                "targetLevel": "S4",
                "liveTenantVerified": False,
                "capturedAt": "2026-08-01",
                "sourceRegister": "./source-register.yaml",
                "sourceIds": config["source_ids"],
            },
        },
        "servers": [{"url": "http://localhost:8080"}],
        "paths": paths,
        "components": deepcopy(full.get("components", {})),
    }
    if "tags" in full:
        result["tags"] = deepcopy(full["tags"])
    return result


def main() -> int:
    settings = Settings(auto_seed=False, contract_dir=CONTRACTS)
    app = create_app(settings)
    full = app.openapi()
    full["info"]["version"] = "0.4.0"
    full["info"]["x-nexus-compatibility"] = {
        "mode": "public-spec",
        "targetLevel": "S4",
        "liveTenantVerified": False,
        "capturedAt": "2026-08-01",
        "sourceRegister": "./source-register.yaml",
    }
    (CONTRACTS / "runtime-public-spec.openapi.yaml").write_text(
        yaml.safe_dump(full, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    for config in PROVIDERS.values():
        schema = _filtered_schema(full, config)
        (CONTRACTS / config["output"]).write_text(
            yaml.safe_dump(schema, sort_keys=False, allow_unicode=True), encoding="utf-8"
        )
    print(
        "PUBLIC SPEC CONTRACT EXPORT PASS\n"
        f"- full operations: {sum(len(v) for v in full['paths'].values())}\n"
        f"- provider contracts: {len(PROVIDERS)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"
SRC = ROOT / "src"


def require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def normalize_route(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", path)


def main() -> int:
    sys.path.insert(0, str(SRC))
    from nexus_admin_twin_lab.app import create_app
    from nexus_admin_twin_lab.compatibility import CompatibilityCatalog
    from nexus_admin_twin_lab.settings import Settings

    errors: list[str] = []
    parsed_count = 0
    for path in sorted(CONTRACTS.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix in {".yaml", ".yml"}:
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8"))
                parsed_count += 1
            except Exception as exc:
                errors.append(f"{path.relative_to(CONTRACTS)}: YAML parse failed: {exc}")
                continue
            require(isinstance(data, dict), f"{path.relative_to(CONTRACTS)}: root must be an object", errors)
            if path.name.endswith("openapi.yaml"):
                require(str(data.get("openapi", "")).startswith("3."), f"{path.name}: OpenAPI 3.x required", errors)
                require(bool(data.get("paths")), f"{path.name}: paths missing", errors)
                for route, item in data.get("paths", {}).items():
                    require(route.startswith("/"), f"{path.name}: invalid route {route}", errors)
                    require(any(method in item for method in ("get", "post", "put", "patch", "delete")), f"{path.name}: {route} has no operation", errors)
            if path.name.endswith("asyncapi.yaml"):
                require(str(data.get("asyncapi", "")).startswith("3."), f"{path.name}: AsyncAPI 3.x required", errors)
                require(bool(data.get("channels")), f"{path.name}: channels missing", errors)
        elif path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
                parsed_count += 1
            except Exception as exc:
                errors.append(f"{path.relative_to(CONTRACTS)}: JSON parse failed: {exc}")

    graphql = CONTRACTS / "cato-twin.graphql"
    require(graphql.exists(), "cato-twin.graphql missing", errors)
    if graphql.exists():
        text = graphql.read_text(encoding="utf-8")
        for operation in ("accountSnapshot", "accountMetrics", "eventsFeed", "auditFeed"):
            require(operation in text, f"GraphQL operation missing: {operation}", errors)

    settings = Settings(auto_seed=False, contract_dir=CONTRACTS, data_dir=ROOT / "data", evidence_dir=ROOT / "data" / "evidence")
    app = create_app(settings)
    # Use FastAPI's generated OpenAPI surface instead of router internals. Newer
    # FastAPI releases retain included routers as nested route objects, so
    # iterating only ``app.routes`` no longer discovers their child endpoints.
    implemented = {
        (method.upper(), normalize_route(path))
        for path, operations in app.openapi().get("paths", {}).items()
        for method in operations
        if method.lower() in {"get", "post", "put", "patch", "delete", "head", "options"}
    }
    register = yaml.safe_load((CONTRACTS / "source-register.yaml").read_text(encoding="utf-8"))
    for capability_id, capability in register.get("capabilities", {}).items():
        for declaration in capability.get("implementation", []):
            method, path = declaration.split(" ", 1)
            require(
                (method, normalize_route(path)) in implemented,
                f"{capability_id}: declared implementation not mounted: {declaration}",
                errors,
            )

    s4 = CompatibilityCatalog(CONTRACTS).evaluate_s4()
    for check in s4["checks"]:
        require(check["passed"], f"S4 {check['id']}: actual={check['actual']} expected={check['expected']}", errors)

    if errors:
        print("CONTRACT VALIDATION: FAIL")
        for error in errors:
            print(f"- {error}")
        return 1
    print("CONTRACT VALIDATION: PASS")
    print(f"- parsed contract assets: {parsed_count}")
    print(f"- official public sources: {s4['source_count']}")
    print(f"- S4 capabilities: {s4['capability_count']}")
    print(f"- mounted API operations: {len(implemented)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

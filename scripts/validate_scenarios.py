from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "scenarios"


def main() -> int:
    errors: list[str] = []
    names: set[str] = set()
    for path in sorted(SCENARIOS.glob("*.yaml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{path.name}: YAML parse failed: {exc}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{path.name}: root must be an object")
            continue
        metadata = data.get("metadata", {})
        name = metadata.get("name")
        if name != path.stem:
            errors.append(f"{path.name}: metadata.name must equal filename")
        if name in names:
            errors.append(f"{path.name}: duplicate scenario name {name}")
        names.add(name)
        spec = data.get("spec", {})
        if int(spec.get("identity_pool", {}).get("count", 0)) <= 0:
            errors.append(f"{path.name}: positive identity_pool.count required")
        for group in spec.get("groups", []):
            if not group.get("name"):
                errors.append(f"{path.name}: group name missing")
        for license_row in spec.get("licenses", []):
            if int(license_row.get("purchased_quantity", 0)) <= 0:
                errors.append(f"{path.name}: purchased_quantity must be positive")
        expected = data.get("expected", {})
        if "workflow_status" not in expected or "evidence_valid" not in expected:
            errors.append(f"{path.name}: expected workflow_status/evidence_valid required")
    if errors:
        print("SCENARIO VALIDATION: FAIL")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"SCENARIO VALIDATION: PASS ({len(names)} scenarios)")
    for name in sorted(names):
        print(f"- {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


RUNTIME_IMAGES = ("app", "publisher", "postgres", "valkey", "nats", "nginx")
VALIDATION_IMAGES = ("microcks",)


def license_names(component: dict[str, object]) -> list[str]:
    result: list[str] = []
    for entry in component.get("licenses", []):
        if "expression" in entry:
            result.append(str(entry["expression"]))
        elif "license" in entry:
            license_data = entry["license"]
            if isinstance(license_data, dict):
                result.append(str(license_data.get("id") or license_data.get("name") or "UNKNOWN"))
    return sorted(set(result)) or ["UNKNOWN"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize image CVEs and CycloneDX license inventory")
    parser.add_argument("--scan-dir", type=Path, required=True)
    parser.add_argument("--sbom-dir", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--licenses", type=Path, required=True)
    parser.add_argument("--risk-acceptance", help="Approved risk-acceptance identifier for remaining High findings")
    args = parser.parse_args()
    images: dict[str, object] = {}
    license_inventory: list[dict[str, object]] = []
    runtime_critical: set[str] = set()
    runtime_high: set[str] = set()
    for image in (*RUNTIME_IMAGES, *VALIDATION_IMAGES):
        scan = json.loads((args.scan_dir / f"{image}.grype.json").read_text(encoding="utf-8"))
        sbom = json.loads((args.sbom_dir / f"{image}.cdx.json").read_text(encoding="utf-8"))
        counts = Counter(
            match.get("vulnerability", {}).get("severity", "Unknown")
            for match in scan.get("matches", [])
        )
        findings = {
            severity: sorted(
                {
                    match["vulnerability"]["id"]
                    for match in scan.get("matches", [])
                    if match.get("vulnerability", {}).get("severity") == severity
                }
            )
            for severity in ("Critical", "High")
        }
        if image in RUNTIME_IMAGES:
            runtime_critical.update(findings["Critical"])
            runtime_high.update(findings["High"])
        images[image] = {
            "scope": "release-runtime" if image in RUNTIME_IMAGES else "validation-tool",
            "components": len(sbom.get("components", [])),
            "severity_counts": dict(sorted(counts.items())),
            "critical_ids": findings["Critical"],
            "high_ids": findings["High"],
        }
        for component in sbom.get("components", []):
            license_inventory.append(
                {
                    "image": image,
                    "name": component.get("name"),
                    "version": component.get("version"),
                    "type": component.get("type"),
                    "licenses": license_names(component),
                }
            )
    status = (
        "FAIL"
        if runtime_critical
        else "PASS_WITH_RISK_ACCEPTANCE"
        if runtime_high and args.risk_acceptance
        else "CONDITIONAL"
        if runtime_high
        else "PASS"
    )
    summary = {
        "status": status,
        "release_runtime_images": list(RUNTIME_IMAGES),
        "validation_tool_images": list(VALIDATION_IMAGES),
        "release_runtime_critical_ids": sorted(runtime_critical),
        "release_runtime_high_ids": sorted(runtime_high),
        "risk_acceptance": args.risk_acceptance,
        "images": images,
        "note": "Validation-tool findings are recorded but excluded from the release-runtime gate.",
    }
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.licenses.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    args.licenses.write_text(json.dumps(license_inventory, indent=2) + "\n", encoding="utf-8")
    print(f"SUPPLY CHAIN GATE: {status}")
    print(f"- release runtime Critical: {len(runtime_critical)}")
    print(f"- release runtime High: {len(runtime_high)}")
    print(f"- license records: {len(license_inventory)}")
    return 1 if status == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tomllib
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+")


def package_name(requirement: str) -> str:
    match = NAME_RE.match(requirement)
    if not match:
        raise ValueError(f"unsupported requirement: {requirement}")
    return match.group(0)


def bom_ref(name: str, installed: str) -> str:
    normalized = name.lower().replace("_", "-")
    return f"pkg:pypi/{normalized}@{installed}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a CycloneDX direct-dependency SBOM")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "sbom.cdx.json")
    parser.add_argument("--extras", default="dev,browser,postgres,nats,valkey,security")
    args = parser.parse_args()

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    requirements = list(project.get("dependencies", []))
    extras = [item.strip() for item in args.extras.split(",") if item.strip()]
    for extra in extras:
        requirements.extend(project.get("optional-dependencies", {}).get(extra, []))

    components: list[dict[str, Any]] = []
    missing: list[str] = []
    seen: set[str] = set()
    for requirement in requirements:
        name = package_name(requirement)
        key = name.lower().replace("_", "-")
        if key in seen:
            continue
        seen.add(key)
        try:
            installed = version(name)
        except PackageNotFoundError:
            missing.append(name)
            continue
        components.append(
            {
                "type": "library",
                "name": name,
                "version": installed,
                "bom-ref": bom_ref(name, installed),
                "purl": bom_ref(name, installed),
                "properties": [
                    {"name": "nexus:declared-requirement", "value": requirement},
                    {"name": "nexus:scope", "value": "direct"},
                ],
            }
        )

    generated = datetime.now(timezone.utc).isoformat()
    serial_seed = f"{project['name']}:{project['version']}:{generated}".encode()
    serial = hashlib.sha256(serial_seed).hexdigest()[:32]
    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{serial[:8]}-{serial[8:12]}-{serial[12:16]}-{serial[16:20]}-{serial[20:32]}",
        "version": 1,
        "metadata": {
            "timestamp": generated,
            "tools": {"components": [{"type": "application", "name": "nexus-sbom-generator", "version": project["version"]}]},
            "component": {
                "type": "application",
                "name": project["name"],
                "version": project["version"],
                "bom-ref": f"pkg:pypi/{project['name']}@{project['version']}",
            },
            "properties": [
                {"name": "nexus:coverage", "value": "direct-dependencies-only"},
                {"name": "nexus:missing-optional-tools", "value": ",".join(sorted(missing)) or "none"},
            ],
        },
        "components": sorted(components, key=lambda item: item["name"].lower()),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(bom, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SBOM GENERATION: PASS")
    print(f"- components: {len(components)}")
    print(f"- missing optional tools: {', '.join(missing) if missing else 'none'}")
    print(f"- output: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

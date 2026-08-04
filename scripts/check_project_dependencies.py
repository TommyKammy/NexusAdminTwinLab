from __future__ import annotations

import argparse
import json
import tomllib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate installed versions for project requirements")
    parser.add_argument("--extras", default="dev,browser", help="Comma-separated optional dependency groups")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "dependency-inventory.json")
    args = parser.parse_args()

    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    raw_requirements = list(project.get("dependencies", []))
    for extra in [value.strip() for value in args.extras.split(",") if value.strip()]:
        raw_requirements.extend(project.get("optional-dependencies", {}).get(extra, []))

    rows = []
    failures = []
    seen: set[str] = set()
    for raw in raw_requirements:
        requirement = Requirement(raw)
        key = requirement.name.lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            installed = version(requirement.name)
            compatible = not requirement.specifier or Version(installed) in requirement.specifier
        except PackageNotFoundError:
            installed = None
            compatible = False
        row = {
            "requirement": raw,
            "package": requirement.name,
            "installed_version": installed,
            "compatible": compatible,
        }
        rows.append(row)
        if not compatible:
            failures.append(row)

    report = {
        "project": project["name"],
        "project_version": project["version"],
        "extras": args.extras,
        "passed": not failures,
        "requirements": rows,
        "failures": failures,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if failures:
        print("PROJECT DEPENDENCY CHECK: FAIL")
        for row in failures:
            print(f"- {row['requirement']}: installed={row['installed_version']}")
        return 1
    print(f"PROJECT DEPENDENCY CHECK: PASS ({len(rows)} distributions)")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

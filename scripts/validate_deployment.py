from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"DEPLOYMENT VALIDATION: FAIL - {message}")


def main() -> int:
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    microcks = yaml.safe_load((ROOT / "compose.microcks.yaml").read_text(encoding="utf-8"))
    services = compose.get("services", {})
    require({"postgres", "valkey", "nats", "app"} <= set(services), "required services missing")
    require(services["postgres"]["image"] == "postgres:18.4-alpine", "PostgreSQL image not pinned")
    require(
        "postgres-data:/var/lib/postgresql" in services["postgres"].get("volumes", []),
        "PostgreSQL 18 volume must mount /var/lib/postgresql",
    )
    require(services["valkey"]["image"] == "valkey/valkey:9.1.1-alpine", "Valkey image not pinned")
    require(services["nats"]["image"] == "nats:2.14.4-alpine", "NATS image not pinned")
    require("microcks" in microcks.get("services", {}), "Microcks service missing")
    require(
        microcks["services"]["microcks"]["image"] == "quay.io/microcks/microcks-uber:1.14.0",
        "Microcks image not pinned",
    )
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    require("USER atl" in dockerfile, "container must run as non-root")
    require("HEALTHCHECK" in dockerfile, "container healthcheck missing")
    entrypoint = ROOT / "scripts" / "entrypoint.sh"
    require(entrypoint.is_file(), "entrypoint missing")
    require(entrypoint.read_text(encoding="utf-8").startswith("#!/usr/bin/env sh"), "entrypoint shebang invalid")
    require(
        'ENTRYPOINT ["/bin/sh", "/app/scripts/entrypoint.sh"]' in dockerfile,
        "Dockerfile must invoke entrypoint through /bin/sh for ZIP portability",
    )
    print("DEPLOYMENT VALIDATION: PASS")
    print("- compose.yaml")
    print("- compose.microcks.yaml")
    print("- Dockerfile")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

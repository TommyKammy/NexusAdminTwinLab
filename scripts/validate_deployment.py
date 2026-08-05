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
    require({"postgres", "valkey", "nats", "app", "publisher"} <= set(services), "required services missing")
    require(services["postgres"]["image"] == "postgres:18.4-alpine", "PostgreSQL image not pinned")
    require(
        "postgres-data:/var/lib/postgresql" in services["postgres"].get("volumes", []),
        "PostgreSQL 18 volume must mount /var/lib/postgresql",
    )
    require(services["valkey"]["image"] == "valkey/valkey:9.1.1-alpine", "Valkey image not pinned")
    require(services["nats"]["image"] == "nats:2.14.4-alpine", "NATS image not pinned")
    require(not services["postgres"].get("ports"), "PostgreSQL must not publish a host port")
    require(not services["valkey"].get("ports"), "Valkey must not publish a host port")
    require(
        all("4222" not in str(port) for port in services["nats"].get("ports", [])),
        "NATS client port must not be published",
    )
    require(not services["app"].get("ports"), "application must not publish directly from the internal network")
    require(not services["publisher"].get("ports"), "publisher must not publish a host port")
    require(not services["nats"].get("ports"), "NATS must not publish directly from the internal network")
    require("gateway" in services, "localhost gateway service missing")
    require(
        services["gateway"].get("ports") == ["127.0.0.1:8080:8080", "127.0.0.1:18222:8222"],
        "gateway ports must bind to localhost",
    )
    require(services["gateway"].get("read_only") is True, "gateway filesystem must be read-only")
    require(compose.get("networks", {}).get("runtime", {}).get("internal") is True, "runtime network must be internal")
    for name in ("postgres", "valkey", "nats", "app", "publisher", "gateway"):
        require("runtime" in services[name].get("networks", []), f"{name} must join the internal runtime network")
    require("ingress" in services["gateway"].get("networks", []), "gateway must join the ingress network")
    for name in ("postgres", "valkey", "nats", "app", "publisher"):
        require("ingress" not in services[name].get("networks", []), f"{name} must not join the ingress network")
    require(".env.colima" in services["postgres"].get("env_file", []), "PostgreSQL secret file missing")
    require(".env.colima" in services["app"].get("env_file", []), "application secret file missing")
    require(".env.colima" in services["publisher"].get("env_file", []), "publisher secret file missing")
    require("POSTGRES_PASSWORD" not in services["postgres"].get("environment", {}), "password must not be inline")
    require("ATL_DATABASE_URL" not in services["app"].get("environment", {}), "database URL must not be inline")
    require(
        services["app"].get("environment", {}).get("ATL_WORKFLOW_LOCK_BACKEND") == "valkey",
        "Compose application must enable the Valkey workflow lock",
    )
    require("ATL_DATABASE_URL" not in services["publisher"].get("environment", {}), "publisher database URL must not be inline")
    require(
        services["publisher"].get("command")
        == ["python", "-m", "nexus_admin_twin_lab", "publish-outbox"],
        "publisher must run as a separate process",
    )
    require(not services["publisher"].get("entrypoint"), "publisher must retain the migration entrypoint")
    require(
        services["publisher"].get("depends_on", {}).get("app", {}).get("condition")
        == "service_healthy",
        "publisher must wait for the application migration and health gate",
    )
    require(
        services["publisher"].get("healthcheck", {}).get("disable") is True,
        "publisher must disable the app HTTP healthcheck",
    )
    require("microcks" in microcks.get("services", {}), "Microcks service missing")
    require(
        microcks["services"]["microcks"]["image"] == "quay.io/microcks/microcks-uber:1.14.0",
        "Microcks image not pinned",
    )
    require(not microcks["services"]["microcks"].get("ports"), "Microcks must not publish directly")
    require(
        "runtime" in microcks["services"]["microcks"].get("networks", []),
        "Microcks must join the internal runtime network",
    )
    require("microcks-gateway" in microcks["services"], "Microcks localhost gateway missing")
    require(
        microcks["services"]["microcks-gateway"].get("ports") == ["127.0.0.1:8585:8585"],
        "Microcks gateway must bind to localhost",
    )
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    require("USER atl" in dockerfile, "container must run as non-root")
    require("COPY docs ./docs" in dockerfile, "container must include compatibility documents")
    require("HEALTHCHECK" in dockerfile, "container healthcheck missing")
    entrypoint = ROOT / "scripts" / "entrypoint.sh"
    require(entrypoint.is_file(), "entrypoint missing")
    entrypoint_text = entrypoint.read_text(encoding="utf-8")
    require(entrypoint_text.startswith("#!/usr/bin/env sh"), "entrypoint shebang invalid")
    require("alembic upgrade head" in entrypoint_text, "entrypoint must migrate to Alembic head")
    require('exec "$@"' in entrypoint_text, "entrypoint must forward the publisher command")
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

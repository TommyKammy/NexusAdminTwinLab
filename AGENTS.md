# AGENTS.md — Nexus Admin Twin Lab

## Mission

Build and validate an offline, Public-Spec S4 simulation plane for SaaS administration.
The project must run without access to real Okta, Freshservice, Microsoft 365, Cato,
or any production tenant.

Current baseline: v0.4.0 Public-Spec S4.
Target: v0.5.0 Colima Platform-Validated Release Candidate.

## Non-negotiable boundaries

- Never add real tenant URLs, tenant IDs, production credentials, API keys, or personal data.
- Live tenant conformance is optional S5 and is not part of this work.
- Preserve this compatibility statement:

```text
Public-spec verified:       Yes
Synthetic behavior tested:  Yes
UI interaction tested:      Yes
Failure behavior tested:    Yes
Live tenant verified:       No
```

- Do not claim PASS for a runtime component merely because its configuration exists.
- Do not remove existing tests or assertions to make a gate pass.
- Do not move to k3s before Colima Docker Compose gates pass.
- Prefer native `linux/arm64`. Use Rosetta only for a specifically proven missing image
  architecture, and document the exception in an ADR.
- Keep PostgreSQL as canonical state. Microcks is the contract/mock plane, not the source of truth.
- Keep the LLM/advisor separated from mutation executors and credentials.

## Read first

1. `PLANS.md`
2. `docs/CODEX_HANDOFF.md`
3. `README.md`
4. `docs/KNOWN_LIMITATIONS.md`
5. `docs/IMPLEMENTATION_STATUS.md`
6. `docs/ARCHITECTURE.md`
7. `compose.yaml`
8. `compose.microcks.yaml`
9. `scripts/run_evaluation.sh`
10. `scripts/microcks_import.sh`

## Repository workflow

- Main integration branch: `codex/colima-platform-validation-v0.5.0`
- Baseline tag: `v0.4.0-s4-baseline`
- Keep changes focused and commit by capability.
- The Local Project supervisor owns the shared Colima profile and Compose stack.
- Worktrees may implement NATS, Valkey, Microcks tooling, or browser runner independently.
- A worktree must not stop or remove the shared stack or volumes.
- Use a unique `COMPOSE_PROJECT_NAME` and port override for isolated worktree integration tests.

## Standard commands

### Host baseline

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e '.[dev,browser,postgres,nats,valkey,security]'
python -m playwright install chromium
bash scripts/run_evaluation.sh
```

### Compose

```bash
docker compose config
docker compose pull
docker compose build --pull app
docker compose up -d
docker compose ps
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/readyz
```

### Microcks

```bash
docker compose -f compose.yaml -f compose.microcks.yaml up -d microcks
sh scripts/microcks_import.sh
sh scripts/microcks_smoke.sh
```

Before final acceptance, replace `microcks-cli:latest` with a pinned version or digest.

## First hardening changes

- Bind published ports to `127.0.0.1`.
- Do not publish PostgreSQL, Valkey, or NATS client ports unless a test requires a temporary
  localhost-only override.
- Add an internal runtime network and prove vendor production domains are unreachable.
- Move local passwords to a gitignored `.env.colima`.
- Keep the application container non-root.

## Required implementation

### NATS

Implement a separate outbox publisher service/CLI. Publish with event ID/message ID,
mark `published_at` only after JetStream acknowledgement, preserve failed rows, retry after
recovery, and make consumers idempotent.

### Valkey

Implement owner-token, TTL, compare-and-delete distributed locking for License Capacity
Sentinel. Keep database dedupe as defense in depth. Fail closed for ticket mutation when the
lock service is unavailable.

### Microcks

Pin runtime and CLI images, make import idempotent, and run actual contract tests against the
application adapter. Save machine-readable and human-readable results.

### Browser

Run Playwright from the host or a separate pinned test-runner image against the containerized
app. Do not put browser binaries in the production app image.

## Evidence rules

For every gate, write evidence under:

```text
artifacts/colima/<timestamp>/
```

Use only these statuses:

```text
PASS
FAIL
NOT IMPLEMENTED / NOT VERIFIED
```

Capture commands, versions, exit codes, logs, environment, image manifests, test results,
screenshots, hashes, and known limitations. Redact secrets even when they are local-only.

## Definition of done

- Host baseline regression passes.
- Colima Compose starts natively on Apple Silicon, or a limited Rosetta exception is documented.
- PostgreSQL persistence and backup/restore are demonstrated.
- Microcks import and contract tests pass against the running app.
- NATS outbox publisher passes outage/restart/duplicate tests.
- Valkey lock passes 20-way concurrency and failure tests.
- Browser tests pass against all vendor admin surfaces.
- Runtime egress to production SaaS endpoints is blocked.
- SBOM, dependency audit, image CVE results, validation report, manifest, and hashes exist.
- A clean extraction of the v0.5.0 release passes the full suite.

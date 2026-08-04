# Codex Handoff — Mac Studio Colima Validation

This repository contains the completed Mac Studio Colima validation of the offline Public-Spec S4 lab.
The next work remains synthetic feature expansion and UAT, not connection to real tenants.

## Baseline facts

- Version: 0.5.0-colima-validated-rc1
- Source ZIP SHA-256:
  `42d2bd9dde5f9a952f099e7f1aeb0ba46e65b1e8858701df393e8612f662f821`
- Git history was not included in the ZIP. Treat the local import commit as the baseline.
- Existing release claims must be independently rerun on this host.
- NATS publisher and Valkey distributed lock are implemented and failure-tested.
- Microcks runtime contract test, browser E2E, recovery, egress, and supply-chain gates are proven under `artifacts/colima/20260801T225253Z/`.

## Target

Operate and UAT the v0.5.0 release candidate on Mac Studio M3 Ultra using the named
Colima profile and Docker Compose, while remaining completely independent from real SaaS tenants.

See `AGENTS.md` and `PLANS.md` for mandatory gates.

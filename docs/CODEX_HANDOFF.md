# Codex Handoff — Mac Studio Colima Validation

This repository was generated and validated without Docker. The next work is not feature
expansion into real tenants. It is platform integration of the existing offline Public-Spec S4 lab.

## Baseline facts

- Version: 0.4.0
- Source ZIP SHA-256:
  `42d2bd9dde5f9a952f099e7f1aeb0ba46e65b1e8858701df393e8612f662f821`
- Git history was not included in the ZIP. Treat the local import commit as the baseline.
- Existing release claims must be independently rerun on this host.
- NATS publisher and Valkey distributed lock are not implemented in the baseline.
- Microcks runtime and contract tests are not proven in the baseline.

## Target

Produce a v0.5.0 release candidate that is validated on Mac Studio M3 Ultra using a named
Colima profile and Docker Compose, while remaining completely independent from real SaaS tenants.

See `AGENTS.md` and `PLANS.md` for mandatory gates.

# Execution Plan — v0.5.0 Colima Platform Validation

## Status legend

- `TODO`
- `IN PROGRESS`
- `PASS`
- `FAIL`
- `NOT IMPLEMENTED / NOT VERIFIED`

## Current status

| Gate | Status | Evidence | Notes |
|---|---|---|---|
| M0 Integrity | PASS | `artifacts/colima/20260801T225253Z/M0_INTEGRITY.md` | Source and all 250 release-manifest entries verified |
| M1 Native Baseline | PASS | `artifacts/colima/20260801T225253Z/M1_NATIVE_BASELINE.md` | 33/33 pytest, 55/55 S4, 83% branch coverage |
| M2 Colima ARM64 | PASS | `artifacts/colima/20260801T225253Z/M2_COLIMA_ARM64.md` | All required images publish native arm64 manifests; no Rosetta |
| M3 Compose Runtime | PASS | `artifacts/colima/20260801T225253Z/M3_COMPOSE_RUNTIME.md` | Internal runtime network plus credential-free localhost gateway |
| M4 Microcks | IN PROGRESS | | Runtime and actual contract execution pending |
| M5 NATS Outbox | NOT IMPLEMENTED / NOT VERIFIED | | Baseline known gap |
| M6 Valkey Lock | NOT IMPLEMENTED / NOT VERIFIED | | Baseline known gap |
| M7 Browser E2E | TODO | | Container target not yet verified |
| M8 Recovery/Security | TODO | | |
| M9 Release | TODO | | |

## Decision log

| Date | Decision | Rationale | ADR／Evidence |
|---|---|---|---|
| 2026-08-02 | ARM64 native; no Rosetta | Every required image publishes linux/arm64 and native smoke returned aarch64 | `artifacts/colima/20260801T225253Z/M2_COLIMA_ARM64.md` |
| 2026-08-02 | Internal runtime plus fixed localhost gateway | Docker internal networks cannot publish ports; credential-free proxy preserves app egress isolation and host UAT | `artifacts/colima/20260801T225253Z/M3_COMPOSE_RUNTIME.md` |
| | Microcks CLI pin | | |
| | NATS publisher process model | | |
| | Valkey failure policy | | |

## Gate M0

- [x] Verify source SHA-256
- [x] Verify release manifest
- [x] Record baseline commit and tag
- [x] Create evidence directory

## Gate M1

- [x] Install host dependencies
- [x] Run full native evaluation
- [x] Record exact test counts and coverage
- [x] Stop if baseline is red

## Gate M2

- [x] Start named Colima profile
- [x] Record Docker context and architecture
- [x] Save image manifests
- [x] Decide ARM64/Rosetta per image

## Gate M3

- [x] Harden compose networking and local secrets
- [x] Build and start stack
- [x] Validate health/readiness/migrations
- [x] Validate persistence and egress isolation

## Gate M4

- [ ] Pin Microcks CLI
- [ ] Import all contracts
- [ ] Run actual contract tests
- [ ] Save results

## Gate M5

- [ ] Implement publisher
- [ ] Add failure/restart/duplicate tests
- [ ] Integrate compose service

## Gate M6

- [ ] Implement lock
- [ ] Add concurrency/failure tests
- [ ] Integrate workflow

## Gate M7

- [ ] Run browser against container app
- [ ] Validate all admin surfaces
- [ ] Save screenshot/trace/console results

## Gate M8

- [ ] Backup/restore
- [ ] NATS persistence
- [ ] Evidence integrity
- [ ] Egress test
- [ ] Dependency/image security

## Gate M9

- [ ] Version bump
- [ ] Documentation update
- [ ] Release artifact
- [ ] Clean extraction rerun
- [ ] Final known-gap statement

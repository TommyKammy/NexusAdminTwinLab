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
| M0 Integrity | TODO | | |
| M1 Native Baseline | TODO | | |
| M2 Colima ARM64 | TODO | | |
| M3 Compose Runtime | TODO | | |
| M4 Microcks | TODO | | |
| M5 NATS Outbox | NOT IMPLEMENTED / NOT VERIFIED | | Baseline known gap |
| M6 Valkey Lock | NOT IMPLEMENTED / NOT VERIFIED | | Baseline known gap |
| M7 Browser E2E | TODO | | Container target not yet verified |
| M8 Recovery/Security | TODO | | |
| M9 Release | TODO | | |

## Decision log

| Date | Decision | Rationale | ADR／Evidence |
|---|---|---|---|
| | ARM64／Rosetta | | |
| | Port／Network | | |
| | Microcks CLI pin | | |
| | NATS publisher process model | | |
| | Valkey failure policy | | |

## Gate M0

- [ ] Verify source SHA-256
- [ ] Verify release manifest
- [ ] Record baseline commit and tag
- [ ] Create evidence directory

## Gate M1

- [ ] Install host dependencies
- [ ] Run full native evaluation
- [ ] Record exact test counts and coverage
- [ ] Stop if baseline is red

## Gate M2

- [ ] Start named Colima profile
- [ ] Record Docker context and architecture
- [ ] Save image manifests
- [ ] Decide ARM64/Rosetta per image

## Gate M3

- [ ] Harden compose networking and local secrets
- [ ] Build and start stack
- [ ] Validate health/readiness/migrations
- [ ] Validate persistence and egress isolation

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

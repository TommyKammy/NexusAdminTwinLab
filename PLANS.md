# Execution Plan — v0.5.0 Colima Platform Validation

## Status legend

- `TODO`
- `IN PROGRESS`
- `PASS`
- `CONDITIONAL PASS`
- `FAIL`
- `NOT IMPLEMENTED / NOT VERIFIED`

## Current status

| Gate | Status | Evidence | Notes |
|---|---|---|---|
| M0 Integrity | PASS | `artifacts/colima/20260801T225253Z/M0_INTEGRITY.md` | Source and all 250 release-manifest entries verified |
| M1 Native Baseline | PASS | `artifacts/colima/20260801T225253Z/M1_NATIVE_BASELINE.md` / `artifacts/colima/2026-08-05-opus5-review-final/REVIEW_REMEDIATION.md` | Historical baseline retained separately; current regression: 53/53 pytest, 59/59 S4, 86.96% branch coverage |
| M2 Colima ARM64 | PASS | `artifacts/colima/20260801T225253Z/M2_COLIMA_ARM64.md` | All required images publish native arm64 manifests; no Rosetta |
| M3 Compose Runtime | PASS | `artifacts/colima/20260801T225253Z/M3_COMPOSE_RUNTIME.md` / remediation evidence | Internal runtime, localhost gateway, and Alembic-only app/publisher startup |
| M4 Microcks | PASS | `artifacts/colima/20260801T225253Z/M4_MICROCKS.md` | 8 artifacts imported; actual adapter test 2/2 steps PASS |
| M5 NATS Outbox | PASS | `artifacts/colima/20260801T225253Z/M5_NATS_OUTBOX.md` | ACK-before-commit, outage recovery, same-ID dedupe, and process restart verified |
| M6 Valkey Lock | PASS | `artifacts/colima/20260801T225253Z/M6_VALKEY_LOCK.md` | 20 HTTP requests produced 1 workflow run and 1 ticket; outage failed closed |
| M7 Browser E2E | PASS | `artifacts/colima/20260801T225253Z/M7_CONTAINER_BROWSER.md` / remediation evidence | Final container gate: 7 admin surfaces, 0 console/page errors |
| M8 Recovery/Security | PASS | `artifacts/colima/20260801T225253Z/M8_RECOVERY_SECURITY.md` / remediation evidence | 0 runtime Critical; 3 High covered by RA-2026-08-02-01 |
| M9 Release | PASS | `docs/VALIDATION_REPORT.md` / `dist/*_MANIFEST.json` | v0.5.0 RC clean extraction full evaluation PASS |

## Decision log

| Date | Decision | Rationale | ADR／Evidence |
|---|---|---|---|
| 2026-08-02 | ARM64 native; no Rosetta | Every required image publishes linux/arm64 and native smoke returned aarch64 | `artifacts/colima/20260801T225253Z/M2_COLIMA_ARM64.md` |
| 2026-08-02 | Internal runtime plus fixed localhost gateway | Docker internal networks cannot publish ports; credential-free proxy preserves app egress isolation and host UAT | `artifacts/colima/20260801T225253Z/M3_COMPOSE_RUNTIME.md` |
| 2026-08-02 | Microcks CLI 1.0.2 pinned by digest | Official stable release, native arm64, actual `OPEN_API_SCHEMA` test verified | `artifacts/colima/20260801T225253Z/M4_MICROCKS.md` |
| 2026-08-02 | Separate NATS publisher with PostgreSQL outbox as source of truth | `published_at` changes only after JetStream PubAck; `Nats-Msg-Id` uses immutable event ID for crash-window dedupe | `artifacts/colima/20260801T225253Z/M5_NATS_OUTBOX.md` |
| 2026-08-02 | Valkey unavailable means workflow mutation fails closed | A weekly environment/scenario lock uses owner token, TTL heartbeat, safe release, plus PostgreSQL idempotency as defense in depth | `artifacts/colima/20260801T225253Z/M6_VALKEY_LOCK.md` |
| 2026-08-02 | RA-2026-08-02-01 approved until fixed Python 3.13 image | Affected tar／HTML parser paths are unused; localhost-only, egress-blocked, non-root synthetic runtime controls apply | `docs/RISK_ACCEPTANCE_RA-2026-08-02-01.md` |
| 2026-08-05 | Public Apache-2.0 repository | Owner intentionally published the Synthetic／public-spec-only Lab; production credentials, tenant data, and vendor assets remain out of scope | `README.md` / `LICENSE` |
| 2026-08-05 | Non-user list pagination deferred after v0.5.0 | Owner accepted the documented 100-result Wave 1 ceiling for UAT; generic server-side pagination moves to the next phase | `docs/KNOWN_LIMITATIONS.md` |
| 2026-08-05 | RA expiry monitored weekly by repository owner | Scheduled GitHub Actions compares the upstream Python index with the approved digest and fails on change | `.github/workflows/ra-base-image-monitor.yml` |
| 2026-08-05 | WCAG 2.2 AA takes priority over exact brand accent values | Separate accessible text tokens preserve vendor hue while keeping normal text contrast at least 4.5:1 | `PRODUCT.md` / `static/vendor.css` |
| 2026-08-05 | Provider validation errors are part of the S4 Wire gate | 422 input failures must retain Okta, Freshservice, Microsoft, or Cato envelopes | `scripts/evaluate_s4.py` |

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

- [x] Pin Microcks CLI
- [x] Import all contracts
- [x] Run actual contract tests
- [x] Save results

## Gate M5

- [x] Implement publisher
- [x] Add failure/restart/duplicate tests
- [x] Integrate compose service

## Gate M6

- [x] Implement lock
- [x] Add concurrency/failure tests
- [x] Integrate workflow

## Gate M7

- [x] Run browser against container app
- [x] Validate all admin surfaces
- [x] Save screenshot/trace/console results

## Gate M8

- [x] Backup/restore
- [x] NATS persistence
- [x] Evidence integrity
- [x] Egress test
- [x] Dependency/image security
- [x] Owner decision for `RA-2026-08-02-01`

## Gate M9

- [x] Version bump
- [x] Documentation update
- [x] Release artifact
- [x] Clean extraction rerun
- [x] Final known-gap statement

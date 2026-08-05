# Nexus Admin Twin Lab v0.5.0 Colima Validation Report

Date: 2026-08-02 (review remediation regression verified 2026-08-05)
Result: **PASS**  
Target: Mac Studio M3 Ultra / dedicated Colima native ARM64 / Docker Compose  
Historical platform evidence: `artifacts/colima/20260801T225253Z/`
Review remediation evidence: `artifacts/colima/2026-08-05-opus5-review-final/`

## Gate results

| Gate | Result | Principal evidence |
|---|---|---|
| M0 Source integrity | PASS | Source SHA-256 and 250/250 release-manifest entries |
| M1 Native baseline | PASS | 53 tests, 86.96% branch coverage, contract, 8 scenarios, S4 59/59 |
| M2 ARM64 architecture | PASS | Native arm64 manifests and `aarch64`, no Rosetta |
| M3 Compose runtime | PASS | Internal network, localhost gateway, non-root app, Alembic-only runtime schema |
| M4 Microcks | PASS | 8 assets imported, executable adapter test 2/2 |
| M5 NATS outbox | PASS | PubAck before commit, outage recovery, same-ID JetStream dedupe |
| M6 Valkey lock | PASS | 20 concurrent HTTP requests produced one run and one ticket |
| M7 Browser E2E | PASS | 7 surfaces, 0 console errors, 0 page errors |
| M8 Recovery/security | PASS | Restore, persistence, egress, SBOM/CVE, approved RA |
| M9 Release | PASS | Full evaluation and clean-extraction rerun |

## Final automated evaluation

- Compile, contract export, contract validation, deployment validation: PASS
- Scenario validation: 8/8
- S4 runtime evaluation: 59/59
- Core pytest: 27 passed
- Workflow/outbox/lock pytest: 23 passed
- RA monitor pytest: 1 passed
- Browser pytest: 2 passed
- Total tests: 53 passed
- Branch coverage: 86.96% (80% gate)
- Performance smoke: p95 0.0428 seconds
- Container browser gate: 7 surfaces, 0 console/page errors
- Microcks: 2/2 cases, 2 executed steps

## Post-remediation Colima runtime verification (2026-08-05)

- Rebuilt and force-recreated only `app` and `publisher` on the dedicated
  `colima-nexus-admin-twin-lab` daemon; all six core services remained running
- Running image IDs matched the newly built `app` and `publisher` image IDs
- SHA-256 matched for all 129 Dockerfile-copied source, contract, scenario,
  migration, documentation, and script files; build-generated `*.egg-info` was excluded
- Conditional requests to `/ui`, all seven vendor surfaces, and four asset paths returned
  `200`, `Cache-Control: no-store`, and no `ETag` or `Last-Modified`
- A legacy empty Scenario activation request returned `422` and left `/lab/state` unchanged;
  the final UAT Scenario was restored to `license-normal`
- Okta, Freshservice, Microsoft, and Cato validation probes returned provider-shaped `422`
  envelopes
- Container Chromium gate passed all seven surfaces with zero console or page errors;
  local evidence: `artifacts/colima/20260805T173055+0900/container-browser/`

## Recovery and persistence

- PostgreSQL custom dump: 106.2 KiB, SHA-256 `d21dcf4722601fa474f769fe9f96af05a232ed179b3764b9b0ed580541cb21af`
- Backup 0.13 seconds; restore 0.17 seconds
- Source and restored counts matched for 8 tables
- Compose `down` without `-v` preserved PostgreSQL, JetStream, and Evidence state
- JetStream before/after: 4 messages, last sequence 4, 2,272 bytes
- Evidence aggregate before/after SHA-256: `673a2e49dbc4a8fe6d3ded9527590d2283e719874d6712c1760730b6218bbb6c`

## Security and supply chain

- Runtime vendor-host egress: 4/4 blocked
- Secret scan: 0 findings; local `.env.colima` ignored and excluded from release
- `pip-audit`: 0 vulnerable Python packages
- Release-runtime Critical image findings: 0
- Remaining unique High findings: 3, covered by approved `RA-2026-08-02-01` until a fixed Python 3.13 image is published
- CycloneDX environment and image SBOMs generated
- OSS license inventory: 4,330 records
- Microcks 1.14.0 is validation-only and stopped outside the contract gate

## Claude Opus 5 re-review remediation

- All five new `NATL-REREV-*` findings are Closed: asset cache safety, provider 422
  envelopes, WCAG AA contrast, Okta limit validation, and publisher／Evidence regression coverage
- Original findings: 23 Closed, 1 documented Partial, 1 approved RA
- NATL-REV-003 Partial: the 1,200-user Okta/M365/Entra directories now have server search, empty state, and 25-row Next/Previous pagination; broader non-user lists remain bounded to their current Wave 1 API result sets
- NATL-REV-018 accepted under `RA-2026-08-02-01`; the pinned upstream digest was unchanged on 2026-08-05
- Runtime `create_all()` paths were removed; CLI initialization and both Compose processes now use Alembic, and publisher waits for app health
- UI／asset responses use `Cache-Control: no-store`; destructive Scenario activation also
  requires API confirmation and an expected-current-Scenario precondition
- Provider input validation retains Okta／Freshservice／Microsoft／Cato wire envelopes and is
  included in the 59-check S4 runtime gate
- WCAG 2.2 AA text contrast is regression-tested in Chromium; Lab text smaller than 11px was removed
- Publisher reconnect／missing-stream behavior and invalid／duplicate Evidence checksum entries
  have dedicated regression coverage
- UAT status: Ready with the documented broader-list pagination limitation and active `RA-2026-08-02-01`

## Compatibility statement

```text
Public-spec verified:       Yes
Synthetic behavior tested:  Yes
UI interaction tested:      Yes
Failure behavior tested:    Yes
Live tenant verified:       No
```

No production SaaS credential, tenant data, live tenant verification, or production vendor call is included in this result.

# Nexus Admin Twin Lab v0.5.0 Colima Validation Report

Date: 2026-08-02  
Result: **PASS**  
Target: Mac Studio M3 Ultra / dedicated Colima native ARM64 / Docker Compose  
Evidence root: `artifacts/colima/20260801T225253Z/`

## Gate results

| Gate | Result | Principal evidence |
|---|---|---|
| M0 Source integrity | PASS | Source SHA-256 and 250/250 release-manifest entries |
| M1 Native baseline | PASS | Contract, 8 scenarios, S4 55/55, full evaluation |
| M2 ARM64 architecture | PASS | Native arm64 manifests and `aarch64`, no Rosetta |
| M3 Compose runtime | PASS | Internal runtime network, localhost-only gateway, non-root app |
| M4 Microcks | PASS | 8 assets imported, executable adapter test 2/2 |
| M5 NATS outbox | PASS | PubAck before commit, outage recovery, same-ID JetStream dedupe |
| M6 Valkey lock | PASS | 20 concurrent HTTP requests produced one run and one ticket |
| M7 Browser E2E | PASS | 7 surfaces, 0 console errors, 0 page errors |
| M8 Recovery/security | PASS | Restore, persistence, egress, SBOM/CVE, approved RA |
| M9 Release | PASS | Full evaluation and clean-extraction rerun |

## Final automated evaluation

- Compile, contract export, contract validation, deployment validation: PASS
- Scenario validation: 8/8
- S4 runtime evaluation: 55/55
- Core pytest: 22 passed
- Workflow/outbox/lock pytest: 18 passed
- Browser pytest: 2 passed
- Total tests: 42 passed
- Branch coverage gate: 80%
- Performance smoke: p95 0.0409 seconds
- Container browser gate: 7 surfaces, 0 console/page errors
- Microcks: 2/2 cases, 2 executed steps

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

## Compatibility statement

```text
Public-spec verified:       Yes
Synthetic behavior tested:  Yes
UI interaction tested:      Yes
Failure behavior tested:    Yes
Live tenant verified:       No
```

No production SaaS credential, tenant data, live tenant verification, or production vendor call is included in this result.

# v0.4.0 → v0.5.0 実行計画

## 1. Gate一覧

| Gate | 名称 | 主成果 | 開始条件 | 完了条件 |
|---|---|---|---|---|
| M0 | Integrity | Clean Git baseline | Source ZIP存在 | SHA／Commit／Tag記録 |
| M1 | Native Baseline | Host評価証跡 | M0 PASS | 既存回帰Green |
| M2 | Colima ARM64 | Runtime inventory | M1 PASS | Image architecture判定 |
| M3 | Compose Integration | App＋PG＋NATS＋Valkey | M2 PASS | Health／Persistence／Isolation |
| M4 | Microcks | Contract Plane実動 | M3 PASS | Import＋Contract Test |
| M5 | NATS Outbox | Event delivery | M3 PASS | Ack／Retry／Restart試験 |
| M6 | Valkey Lock | Concurrent safety | M3 PASS | 20並列で1実行 |
| M7 | Browser E2E | 7 Surface回帰 | M4～M6統合 | Chromium／State convergence |
| M8 | Recovery/Security | 運用受入 | M7 PASS | Restore／Egress／CVE |
| M9 | Release | v0.5.0 RC | M0～M8 PASS | Clean extraction再試験 |

## 2. Critical Path

```text
M0 → M1 → M2 → M3 → M4 ┐
                      M5 ├→ M7 → M8 → M9
                      M6 ┘
```

M4、M5、M6はM3後に並列化できる。ただしMergeと統合試験はSupervisorが行う。

## 3. 実装タスク

### M0 Integrity

- [ ] ZIP SHA-256確認
- [ ] Clean extraction
- [ ] Git初期化
- [ ] Baseline commit
- [ ] `v0.4.0-s4-baseline` tag
- [ ] Handoff overlay commit
- [ ] Feature branch作成

### M1 Native Baseline

- [ ] Python 3.13確認
- [ ] venv／依存導入
- [ ] Chromium導入
- [ ] Contract validation
- [ ] S4 evaluation
- [ ] Scenario 8件
- [ ] Pytest／Coverage
- [ ] Browser capture
- [ ] SBOM／dependency inventory

### M2 Colima／Architecture

- [ ] Colima profile作成
- [ ] Docker Context確認
- [ ] `aarch64` runtime確認
- [ ] Image Manifest保存
- [ ] Microcks ARM64判定
- [ ] Rosetta要否ADR
- [ ] Disk／Memory baseline記録

### M3 Compose Integration

- [ ] localhost bind
- [ ] internal network
- [ ] `.env.colima`
- [ ] Compose config validation
- [ ] Image build／pull
- [ ] Health／Ready
- [ ] Migration
- [ ] Seed
- [ ] Sentinel
- [ ] Evidence
- [ ] Restart persistence
- [ ] down/up persistence
- [ ] Runtime egress deny
- [ ] Container logs／metrics

### M4 Microcks

- [ ] Microcks起動
- [ ] CLI pin
- [ ] Contract Import
- [ ] Import冪等性
- [ ] Service Inventory
- [ ] REST Contract Test
- [ ] GraphQL Contract Test
- [ ] AsyncAPI validation
- [ ] JUnit／JSON result
- [ ] Failure evidence

### M5 NATS

- [ ] Publisher CLI/service
- [ ] Batch selection／row lock
- [ ] JetStream stream／subject
- [ ] Message ID
- [ ] Ack handling
- [ ] Retry／backoff
- [ ] Attempt／error persistence
- [ ] Metrics
- [ ] Outage recovery test
- [ ] Kill window tests
- [ ] Consumer idempotency

### M6 Valkey

- [ ] Lock key design
- [ ] Owner token
- [ ] TTL
- [ ] Safe release
- [ ] Extension／timeout
- [ ] Failure policy
- [ ] 20 concurrency test
- [ ] process-kill recovery
- [ ] Valkey outage test
- [ ] Evidence／metrics

### M7 Browser／E2E

- [ ] Host Playwright→Container App
- [ ] 7 Admin Surface
- [ ] Lab Control Center
- [ ] Scenario／Fault操作
- [ ] Purview async flow
- [ ] Cato GraphQL UI
- [ ] Okta／Freshservice flows
- [ ] Console error check
- [ ] Trace／Screenshot
- [ ] API／UI state convergence

### M8 Recovery／Security

- [ ] pg_dump
- [ ] restore to clean DB
- [ ] data reconciliation
- [ ] Evidence hash
- [ ] NATS restart／replay
- [ ] Valkey loss recovery
- [ ] egress isolation
- [ ] API key mode
- [ ] secret scan
- [ ] pip-audit
- [ ] image CVE scan
- [ ] SBOM update
- [ ] license inventory

### M9 Release

- [ ] Version 0.5.0
- [ ] Changelog
- [ ] Architecture
- [ ] Runbook
- [ ] Known Limitations
- [ ] Traceability
- [ ] Validation Report
- [ ] Manifest
- [ ] SHA-256
- [ ] ZIP
- [ ] Clean extraction test
- [ ] release tag candidate

## 4. Exit Criteria別の判断

### 必須PASS

- Public-Spec S4 regression
- Compose Runtime
- PostgreSQL persistence
- Microcks Contract Test
- NATS Publisher
- Valkey Lock
- Browser E2E
- Egress isolation
- Backup／Restore
- Critical Security findingなし

### 条件付きPASS

- MicrocksだけRosetta：ADR、Performance測定、限定`platform`指定があること
- High CVE：Runtime非到達、修正版なし、期限付きRisk Acceptanceがあること

### PASS不可

- `latest` imageが残る
- Production URLへ到達可能
- NATS／ValkeyがConnectivityだけで「統合済み」とされる
- Evidenceなし
- Existing test削除によるGreen化
- Volume削除で状態喪失するのにRecovery未確認

# Mac Studio / Colima Validation Checklist

## A. Host

- [ ] `uname -m` = `arm64`
- [ ] macOS Version記録
- [ ] Colima Version記録
- [ ] Docker Client／Server Version記録
- [ ] Docker Compose Version記録
- [ ] Python 3.13 Version記録
- [ ] Git Version記録
- [ ] Disk空き容量50 GiB以上
- [ ] Profile名=`nexus-admin-twin-lab`
- [ ] Docker Contextが当該Profile

## B. Source Integrity

- [ ] Source ZIP SHA-256=`42d2bd9dde5f9a952f099e7f1aeb0ba46e65b1e8858701df393e8612f662f821`
- [ ] Release Manifest検証
- [ ] Clean extraction
- [ ] Git baseline commit
- [ ] Baseline tag
- [ ] Working tree clean

## C. Native Baseline

- [ ] Contract Corpus 197/197または更新後の全件PASS
- [ ] Runtime Assertion 59/59または更新後の全件PASS
- [ ] Pytest 53/53以上PASS
- [ ] Coverage 80%以上
- [ ] Scenario 8/8 PASS
- [ ] Evidence 8/8 PASS
- [ ] 7 Admin Surface browser PASS
- [ ] Secret check PASS

## D. ARM64 Images

- [ ] Python image arm64
- [ ] PostgreSQL image arm64
- [ ] Valkey image arm64
- [ ] NATS image arm64
- [ ] Microcks image arm64または例外ADR
- [ ] Microcks CLI image arm64または例外ADR
- [ ] `latest` tagなし
- [ ] Rosetta使用有無記録

## E. Compose Hardening

- [ ] App portは127.0.0.1 bind
- [ ] Microcks portは127.0.0.1 bind
- [ ] PostgreSQLはHost非公開
- [ ] ValkeyはHost非公開
- [ ] NATS clientはHost非公開
- [ ] Runtime internal network
- [ ] Production SaaS egress失敗
- [ ] Local secretはGit外
- [ ] Containerはnon-root
- [ ] Healthcheckあり

## F. Compose Runtime

- [ ] `docker compose config` PASS
- [ ] pull PASS
- [ ] app build PASS
- [ ] PostgreSQL healthy
- [ ] Valkey healthy
- [ ] NATS healthy
- [ ] App healthy／ready
- [ ] Migration PASS
- [ ] Seed PASS
- [ ] Sentinel PASS
- [ ] Evidence生成
- [ ] Restart後保持
- [ ] down/up後保持

## G. Microcks

- [ ] 1.14.0 runtime起動
- [ ] CLI version/digest固定
- [ ] Import PASS
- [ ] Re-import PASS
- [ ] Okta Contract Test
- [ ] Freshservice Contract Test
- [ ] Microsoft Graph Contract Test
- [ ] Cato GraphQL Contract Test
- [ ] AsyncAPI検証
- [ ] Test result保存

## H. NATS

- [ ] Outbox Publisher実装
- [ ] JetStream stream作成
- [ ] Ack後published更新
- [ ] NATS停止時Outbox保持
- [ ] 復旧後送信
- [ ] process kill試験
- [ ] duplicate safety
- [ ] metrics／logs

## I. Valkey

- [ ] Lock実装
- [ ] Owner token
- [ ] TTL
- [ ] Safe release
- [ ] 20並列で1実行
- [ ] Ticket 1件
- [ ] process kill recovery
- [ ] outage fail closed

## J. Browser／E2E

- [ ] Lab Control Center
- [ ] Okta
- [ ] Freshservice
- [ ] M365 Admin
- [ ] Entra
- [ ] Intune
- [ ] Purview
- [ ] Cato
- [ ] JS console errorなし
- [ ] Screenshot／Trace
- [ ] UI/API state一致

## K. Recovery

- [ ] pg_dump
- [ ] clean restore
- [ ] count／hash比較
- [ ] NATS persistence
- [ ] Evidence hash
- [ ] Valkey loss許容
- [ ] RPO／RTO測定

## L. Security／Supply Chain

- [ ] API key mode試験
- [ ] Permit negative test
- [ ] Production route 0
- [ ] Secret finding 0
- [ ] pip-audit
- [ ] image CVE scan
- [ ] CycloneDX SBOM
- [ ] OSS license inventory
- [ ] Critical finding 0

## M. Release

- [ ] v0.5.0 version
- [ ] Changelog
- [ ] docs update
- [ ] Validation Report
- [ ] Manifest
- [ ] SHA-256
- [ ] ZIP integrity
- [ ] Clean extraction rerun
- [ ] Remaining Known Gaps

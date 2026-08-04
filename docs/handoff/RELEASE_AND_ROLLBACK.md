# Release and Rollback Plan

## 1. Branch／Tag

```text
main
  tag: v0.4.0-s4-baseline

codex/colima-platform-validation-v0.5.0
  candidate tag: v0.5.0-colima-validated-rc1
```

## 2. Commit方針

推奨Commit単位：

```text
chore: harden colima compose networking
feat: add nats outbox publisher
feat: add valkey workflow lock
chore: pin microcks cli and add contract tests
ci: add container integration and browser gates
docs: publish v0.5.0 validation evidence
```

NATS、Valkey、Microcksを一つの巨大Commitへ混ぜない。

## 3. Release Artifact

```text
Nexus_Admin_Twin_Lab_Wave1_S4_v0.5.0-colima-validated-rc1.zip
VALIDATION_REPORT.md
PACKAGE_VERIFICATION.md
MANIFEST.json
SBOM.cdx.json
SHA256SUMS.txt
```

Release ZIPには次を含めない。

- `.git`
- `.env.colima`
- Local Credential
- Cache／venv
- PostgreSQL／NATS／Valkey raw volume
- 個人情報
- Host固有絶対Path

## 4. Release Gate

1. Working tree clean
2. Native test Green
3. Compose test Green
4. Microcks Contract Test Green
5. NATS／Valkey integration Green
6. Browser Green
7. Recovery Green
8. Security Green
9. Clean extraction再試験
10. Manifest／SHA-256一致

## 5. Rollback

### Code rollback

- `v0.4.0-s4-baseline`へ戻す
- v0.5.0のDB migrationがある場合、downgrade手順を事前試験
- Contract Corpusを削除しない

### Runtime rollback

- v0.4.0 app imageへ切替
- PostgreSQL Backupから復旧
- NATS Publisherを停止してOutbox modeへ戻す
- Valkey LockをFeature Flagで無効化し、単一Runner運用へ戻す
- Microcks障害時はContract Planeだけ切り離し、Kernelを継続

### Colima rollback

Colima profileを削除する前に：

- `pg_dump`
- Evidence export
- Contract result export
- NATS stream inventory
- Volume list
- Diagnostics archive

## 6. Destructive Operation

次は明示的な`--volumes`または`CONFIRM_DESTROY=YES`なしに実行しない。

```text
docker compose down -v
docker volume rm
colima delete
rm -rf artifacts/evidence
```

## 7. Exit criteria

Rollback完了とは、単にContainerが起動することではない。

- State row count
- License snapshot
- Ticket dedupe key
- Audit record
- Outbox status
- Evidence hash

が復旧前後で一致することを確認する。

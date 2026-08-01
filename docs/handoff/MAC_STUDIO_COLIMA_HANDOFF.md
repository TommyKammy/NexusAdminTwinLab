# Nexus Admin Twin Lab
# Mac Studio M3 Ultra / Colima / Codex App 引継ぎ書

- 対象リリース：v0.4.0 Public-Spec S4
- 目標リリース：v0.5.0 Colima Platform-Validated RC
- 推奨ホスト：Mac Studio M3 Ultra / Apple Silicon
- 作業方式：Codex app Local Projectを主系、必要時のみWorktreeを併用
- 実テナント接続：禁止・不要

## 1. 引継ぎの目的

v0.4.0は、SQLite／ローカルPythonでPublic-Spec S4、33件のPytest、
55件のRuntime Assertion、7 Admin SurfaceのChromium操作まで評価済みである。
一方、成果物生成環境にDockerがなかったため、次の項目は未実証である。

| 未実証・未接続 | 現状 |
|---|---|
| Docker Compose Runtime | 定義済み、実起動未検証 |
| PostgreSQL Container | MigrationはSQLite／PostgreSQL互換設計、Container未検証 |
| NATS JetStream | Container定義とOutboxはあるがPublisher未実装 |
| Valkey | Container定義はあるがDistributed Lock未実装 |
| Microcks Runtime | Compose、Contract、Import scriptのみ |
| Browser from containerized stack | Host内アプリへの試験のみ |
| Backup／Restore | Runbook設計のみ |
| Runtime egress isolation | Application denylist中心、Compose network未強制 |
| Image CVE／multi-arch | 直接依存SBOMのみ、Host Runtime未評価 |

Mac Studioでは、これらを「動いた」ではなく、Evidenceを残してGate判定する。

## 2. なぜColimaなのか

Mac Studio M3 UltraはApple Siliconであり、ColimaはDocker CLI／Composeを使うための
軽量Linux VMを提供する。初期検証では、Docker Desktop固有機能へ依存せず、
本番候補に近いLinux Container Runtimeを再現できる。

推奨構成：

```text
Colima profile: nexus-admin-twin-lab
Runtime:        docker
Architecture:   aarch64
VM:             Apple Virtualization.framework (VZ)
Mount:          VirtioFS
CPU:            12
Memory:         24 GiB
Disk:           150 GiB
Rosetta:        disabled by default
```

M3 Ultraの全資源を割り当てない。Codex、IDE、ブラウザ、ローカルLLM等と共存できる
保守的な初期値である。性能試験で不足が確認された場合だけ増やす。

## 3. 到達目標

### v0.5.0の必須条件

- Source ZIPのSHA-256を確認し、Clean Repositoryを作成
- Native Python基準試験を再実行し、v0.4.0の基準を確認
- 全Container Imageについて`linux/arm64`対応を検査
- App＋PostgreSQL＋NATS＋ValkeyをCompose起動
- Migration、Seed、Scenario、EvidenceをPostgreSQL上で検証
- App／DB再起動後も状態が保持される
- Microcks 1.14.0を起動し、ContractをImport
- Microcks CLIの`latest`をVersionまたはDigestへ固定
- Microcksから実App AdapterへContract Testを実行
- Outbox Publisherを実装し、NATS Ack後だけ`published_at`を更新
- Valkey Lockを実装し、同時Workflow二重実行を防止
- Host ChromiumからContainer Appの7 Admin Surfaceを操作
- Container egressを制限し、Production SaaSへの到達不能を検証
- Backup／Restore、Fault、Restart、Security、SBOM／CVE評価
- Validation Report、Manifest、Evidenceを含むv0.5.0 RCを生成

### v0.5.0で行わないもの

- 実Okta／Freshservice／M365／Cato接続
- S5 Live Tenant Conformance
- k3s移行
- Keycloak／OpenBaoの本格統合
- UC-02～UC-05の全面実装
- 本番用Credential管理

## 4. Codex appの使い方

### 4.1 最初はLocal Projectで開始

Colima profile、Docker context、Compose stack、Port、Volumeを操作する主スレッドは、
Codex appのLocal Projectとして一つだけ置く。複数Worktreeが同じCompose Projectを
同時操作すると、PortとVolumeが競合し、評価証跡が混ざるためである。

主スレッドの責務：

- Baseline検証
- Colima／Compose所有
- Database Migration
- Integration Test
- Worktree差分のReview／Merge
- Release Evidence生成

### 4.2 Worktreeは独立実装に限定

BaselineがGreenになった後、次は並列化してよい。

| Worktree | 責務 | Shared Compose利用 |
|---|---|---|
| `codex/nats-outbox` | Outbox Publisher、Unit Test | 原則なし |
| `codex/valkey-lock` | Distributed Lock、Concurrency Test | 原則なし |
| `codex/microcks-contract` | CLI pin、Import、Contract Test | Supervisorのみ起動 |
| `codex/browser-runner` | Host／Container Browser Gate | 独自Project名なら可 |

Worktree側がContainerを必要とする場合、`COMPOSE_PROJECT_NAME`、Host Port、Volume名を
固有化する。Shared stackを止める操作はSupervisorだけが行う。

## 5. Repository初期化

ZIPにはGit metadataが含まれないため、宣言済みの過去Commit IDをそのまま復元できない。
次の2 Commitで履歴を開始する。

```text
1. chore: import Nexus Admin Twin Lab v0.4.0 S4 baseline
2. docs: add Mac Studio Codex handoff
```

推奨：

```bash
bash scripts/prepare_repository.sh
```

生成されるもの：

```text
main
└── tag: v0.4.0-s4-baseline

codex/colima-platform-validation-v0.5.0
```

## 6. Colima初期化

```bash
bash scripts/bootstrap_colima.sh --install
```

既にHomebrew、Colima、Docker CLI、Compose Pluginがある場合：

```bash
bash scripts/bootstrap_colima.sh
```

確認：

```bash
colima status nexus-admin-twin-lab
docker context show
docker version
docker compose version
docker run --rm --platform linux/arm64 alpine uname -m
```

期待する`uname -m`は`aarch64`である。

## 7. 最初に修正するSecurity事項

現行`compose.yaml`は、開発用PortをHost全Interfaceへ公開する形式である。
Mac Studio上の正式Gate前に次を修正する。

### 7.1 Port Binding

```yaml
app:
  ports:
    - "127.0.0.1:8080:8080"

microcks:
  ports:
    - "127.0.0.1:8585:8080"
```

PostgreSQL、Valkey、NATS Client Portは原則Hostへ公開しない。
NATS monitoringを必要とする場合だけlocalhostへ公開する。

```yaml
nats:
  ports:
    - "127.0.0.1:82229:8222"
```

### 7.2 Runtime Egress

実SaaSへ接続しないという方針を、アプリケーション設定だけでなくContainer Networkでも
強制する。Image build／pull時のInternet接続と、Runtime appの外向き通信を分離する。

推奨：

- Runtime servicesは`internal: true`のCompose networkへ接続
- Hostからのlocalhost published portだけ許可
- Contract sourceの更新は別の明示的なmaintenance taskで実施
- `graph.microsoft.com`、Okta、Freshservice、Cato等への到達試験が失敗することをEvidence化

### 7.3 Local Credential

現行の`atl-local-only`はSynthetic Local Passwordだが、Git固定値を正式Gateで使い続けない。
`.env.colima`を生成し、Local-only random valueを設定する。実Credentialは使わない。

## 8. ARM64 Gate

以下のイメージを検査する。

```text
python:3.13-slim
postgres:18.4-alpine
valkey/valkey:9.1.1-alpine
nats:2.14.4-alpine
quay.io/microcks/microcks-uber:1.14.0
Microcks CLI image（固定後）
```

```bash
bash <handoff>/scripts/host_preflight.sh
```

判断：

- `linux/arm64`あり：Nativeで利用
- 特定Imageだけなし：そのImageだけ`platform: linux/amd64`を検討
- Microcksだけamd64の場合：専用Rosetta Profileまたは代替起動方法を評価
- 全stackを安易にamd64へ落とさない

Rosettaを使う場合、理由、対象Image、Performance差、撤退条件をADRへ記録する。

## 9. Compose Gate

```bash
cd /Users/tsinfra/Dev/Nexus-Admin-Twin-Lab
bash <handoff>/scripts/run_compose_gate.sh
```

これは基礎Runtime Gateであり、NATS PublisherとValkey Lockの実装完了を意味しない。
Connectivityだけと、実業務結合を明確に区別する。

### 必須確認

- `docker compose config`成功
- App image build成功
- 全service healthy
- `/healthz`、`/readyz`成功
- PostgreSQL migration成功
- `license-critical` Seed成功
- Sentinel実行成功
- Evidence生成
- App restart後に状態保持
- PostgreSQL restart後に状態保持
- 7 Admin SurfaceへHost Browserから到達

## 10. Microcks Gate

現行`microcks_import.sh`はCLI Imageに`latest`を使用している。これは最終受入不可。
Codexは以下を行う。

1. Microcks 1.14.0と互換なCLI Versionを確認
2. Version TagまたはImage Digestへ固定
3. ARM64 Manifestを確認
4. Importを冪等化
5. Import済みService／Versionを検査
6. AppのOpenAPI／GraphQL／AsyncAPIにContract Testを実行
7. 結果をJSON／JUnit／MarkdownでEvidence化
8. MicrocksをCanonical Stateの正本にしない

対象：

```text
contracts/okta-twin.openapi.yaml
contracts/freshservice-twin.openapi.yaml
contracts/microsoft-graph-twin.openapi.yaml
contracts/cato-twin.graphql
contracts/license-events.asyncapi.yaml
contracts/runtime-public-spec.openapi.yaml
```

## 11. NATS Outbox Publisher

### 11.1 必須設計

- Transaction内でDomain ChangeとOutbox rowを同時保存
- Publisherは未送信rowを一定数Lockして取得
- NATS JetStreamへEvent IDをMessage IDとして送信
- Server Ack後だけ`published_at`更新
- Publish失敗時はrowを未送信のまま残す
- Backoff、Attempt Count、Last Errorを保持
- Process再起動後に再送
- Consumer側もEvent IDで冪等

### 11.2 推奨構成

PublisherはWeb API processへ埋め込まず、独立CLI／serviceにする。

```text
services:
  app:
  outbox-publisher:
    command: ["atl", "publish-outbox", "--forever"]
```

### 11.3 受入試験

- 通常Publish
- NATS停止中のOutbox蓄積
- NATS復旧後の再送
- Ack前process kill
- Ack後DB更新前process kill
- 同一Eventの重複Publishに対するConsumer冪等性
- Consumer Lag／DLQ相当の監視

## 12. Valkey Distributed Lock

### 12.1 対象

`License Capacity Sentinel`の同一週・同一Scenario・同一Environmentの同時実行を防ぐ。
DB Dedupe Keyは第二防衛線として維持する。

### 12.2 必須条件

- Owner token付きLock
- TTL
- Compare-and-deleteによる安全な解放
- Lock延長または処理時間上限
- Valkey障害時はTicket mutationをFail Closed
- Lock取得失敗を正常な「別実行中」として記録
- Correlation IDとLock KeyをEvidenceへ記録

### 12.3 受入試験

- 20並列起動でWorkflow実行は1件
- Ticket作成も1件
- Lock保持process kill後、TTL経過で回復
- 他OwnerのLockを解放できない
- Valkey停止時に二重mutationしない

## 13. Browser／UI Gate

初回はHost venvのPlaywrightから、Container Appへ接続する。
App image自体にBrowserを混載しない。

```bash
BASE_URL=http://127.0.0.1:8080 \
  PYTHONPATH=src \
  pytest -m browser -q
```

対象：

- `/ui`
- `/okta-admin`
- `/freshservice`
- `/m365-admin`
- `/entra-admin`
- `/intune-admin`
- `/purview`
- `/cato`

最終的にCI用の独立Browser Test Runnerを追加する場合、PlaywrightとBrowser Imageを
Version固定し、Application Runtime ImageへBrowserを含めない。

## 14. Persistence／Backup／Restore Gate

最低限：

- App restart
- PostgreSQL restart
- `docker compose down`（Volume保持）→up
- `pg_dump`取得
- 別DatabaseへRestore
- Row count、Scenario、Ticket、Audit、Outboxの整合性検査
- Evidence VolumeのFile hash検査
- ValkeyはCache／Lockとして復旧可能であること
- NATS JetStream Volumeの再起動後再生

Volume削除を伴う試験は、Backup取得と明示フラグなしに実行しない。

## 15. 完了時の成果物

```text
artifacts/colima/<timestamp>/
├── environment.json
├── host-preflight.txt
├── image-manifests/
├── docker-compose-config.yaml
├── docker-compose-ps.json
├── container-inspect/
├── logs/
├── migration.log
├── native-evaluation.log
├── compose-evaluation.log
├── microcks-import.log
├── microcks-contract-results/
├── nats-outbox-results/
├── valkey-concurrency-results/
├── browser-screenshots/
├── persistence-results/
├── backup-restore-results/
├── security-results/
├── sbom/
├── VALIDATION_REPORT.md
└── SHA256SUMS.txt
```

## 16. Definition of Done

- `bash scripts/run_evaluation.sh`がHost NativeでGreen
- Compose stackがARM64 NativeでGreen、または限定Rosetta例外がADR化
- PostgreSQLがCanonical Stateの正本として動作
- Microcks Contract Testが実Appへ成功
- NATS Publisherが実装され、Failure Testを通過
- Valkey Lockが実装され、Concurrency Testを通過
- Browser GateがContainer Appに対して成功
- Egress Isolationが実証
- Backup／Restoreが成功
- 重大CVE、Secret漏えい、Production routeが0
- Known Limitations、Architecture、Runbook、Traceabilityを更新
- v0.5.0 ArtifactをClean extractionから再試験
- 未実証項目をPASSとして扱っていない

# Wave 1 Public-Spec S4 アーキテクチャ

## 1. 構成

```text
Nexus AI / Executors
    ├── Okta-compatible REST
    ├── Freshservice-compatible REST
    ├── Microsoft Graph-compatible REST/OData
    ├── Cato-compatible GraphQL
    └── Browser Worker
             │
             ├── Okta Admin Twin UI
             ├── Freshservice Twin UI
             ├── M365 Admin Twin UI
             ├── Entra Admin Twin UI
             ├── Intune Admin Twin UI
             ├── Purview Twin UI
             └── Cato Management Twin UI
                         │
                         ▼
                 Admin Twin Kernel
             Canonical State / Scenario
             Fault / Webhook / Audit
             Evidence / Async Jobs
```

## 2. 責務境界

### Product-specific Admin Surfaces

製品ごとの情報アーキテクチャ、用語、一覧、詳細、フィルター、非同期表示を再現します。
公式ロゴ、CSS、JavaScript、画像は使用しません。

### Provider Compatibility APIs

- Okta REST／System Log／Event Hook
- Freshservice Ticket／Conversation／Workflow Webhook
- Microsoft Graph／OData／Purview Audit Search
- Cato GraphQL monitoring subset

Provider固有Wire FormatはFacadeでCanonical Modelへ変換します。

### Admin Twin Kernel

Canonical State、Cross-SaaS状態遷移、Scenario、Fault、Async Job、監査、Evidenceを
正本として管理します。UIとAPIは同じStateを参照します。

### Contract Corpus

`contracts/source-register.yaml`を出典台帳とし、Provider Profile、Golden Example、
Error Example、OpenAPI／GraphQL／AsyncAPI、Known GapをGitで管理します。
実テナントからのResponse取得は前提にしません。

### Microcks（任意）

Contract Catalog、Mock、Contract Testを補助します。Microcks Stateful Mockは単一API内の
短期状態に限定し、Canonical Stateの正本にはしません。

## 3. Cross-SaaS State例

```text
Okta Admin TwinでApp_CatoへUserを追加
  → Okta Group Membership更新
  → System Log生成
  → Event Hook配送
  → Synthetic SCIM Job生成
  → 設定遅延後にCato側User状態へ反映
  → Cato Audit Event生成
```

Wave 1ではUC-01のGroup／License／Ticket状態を完全実装し、上記SCIM連鎖は拡張可能な
Canonical ModelとEvent Hook基盤まで実装しています。

## 4. Failure Semantics

- `before`：副作用前に失敗
- `after`：副作用は成立したが応答を失う
- Page指定Fault
- Webhook重複、遅延、順序逆転、Timeout、5xx
- Response Lost時はDedupe Keyで照合し、二重mutationを回避
- 不完全なページ取得値を業務判定へ使わない

## 5. Data Ownership

| Data | System of Record |
|---|---|
| Synthetic Identity／Group | PostgreSQL／SQLite |
| Ticket／Workflow | PostgreSQL／SQLite |
| Device／Sign-in／Audit／Cato Site | PostgreSQL／SQLite |
| Contract／Source／Scenario | Git |
| Evidence | Filesystem、将来S3 |
| Ephemeral Lock | Valkey（owner token／TTL heartbeat／safe release） |
| Event delivery | PostgreSQL Outbox → NATS JetStream（PubAck後commit） |

## 6. Colima Runtime v0.5.0

```text
localhost:8080/18222 → non-root gateway → internal runtime network
                                           ├─ app → PostgreSQL
                                           ├─ publisher → PostgreSQL / NATS JetStream
                                           └─ app → Valkey workflow lock
```

- 専用Colima profile `nexus-admin-twin-lab`を使用し、default profileの既存workloadと分離します。
- Host公開は`127.0.0.1:8080`と`127.0.0.1:18222`のみです。
- PostgreSQL、Valkey、NATS、app、publisherはHost portを公開しません。
- `runtime` networkは`internal: true`で、Production SaaSへのegressを遮断します。
- Microcksと専用gatewayは契約検証時だけoverlayで起動し、UAT core runtimeには含めません。

# Nexus Admin Twin Lab — Wave 1 Public-Spec S4

Nexus Admin Twin Labは、実際のOkta、Freshservice、Microsoft 365、Catoへ接続せず、
公式公開仕様とSynthetic Dataだけで管理操作を検証する隔離Simulation Planeです。
本Repositoryは、Synthetic／public-spec-onlyの安全境界を前提にApache-2.0で意図的に公開しています。

このリリース（v0.5.0 Colima validated RC）は、Wave 1のLicense Capacity Sentinelに加え、製品別の
Admin Dashboardクローン、公開仕様由来のGolden Contract Corpus、Webhook挙動、
Microsoft Graph／Purview、Cato GraphQLの対象サブセットを実装しています。

## 互換性の表明

```text
Public-spec verified:       Yes
Synthetic behavior tested:  Yes
UI interaction tested:      Yes
Failure behavior tested:    Yes
Live tenant verified:       No
```

本リリースの最高到達点は**S4**です。S4は「同一Capabilityを複数の公式公開資料で
裏付け、Wire、Behavior、UI Interactionを自動試験した状態」を意味します。
実テナント／公式Sandbox照合（S5）は任意であり、起動・受入の必須条件ではありません。

## 検証済みリリース結果

| Gate | 結果 |
|---|---:|
| Corpus provenance | 197/197 PASS |
| Runtime S4 assertions | 59/59 PASS |
| Pytest | 53/53 PASS |
| Coverage | 86.96% branch coverage (80% gate) PASS |
| UC-01 scenarios | 8/8 PASS |
| Evidence integrity | 8/8 PASS |
| Admin surfaces | 7（実Chromium操作） |
| Official public sources | 27 |
| Colima runtime | native arm64、6 core services |
| Runtime Critical / High CVE | 0 / 3（High 3件はRA-2026-08-02-01適用） |
| Corroborated capabilities | 6 |

詳細は`docs/VALIDATION_REPORT.md`を参照してください。

## 起動後の画面

- Lab Control Center: `http://127.0.0.1:8080/ui`
- Okta Admin Twin: `http://127.0.0.1:8080/okta-admin`
- Freshservice Twin: `http://127.0.0.1:8080/freshservice`
- Microsoft 365 Admin Twin: `http://127.0.0.1:8080/m365-admin`
- Microsoft Entra Admin Twin: `http://127.0.0.1:8080/entra-admin`
- Microsoft Intune Admin Twin: `http://127.0.0.1:8080/intune-admin`
- Microsoft Purview Twin: `http://127.0.0.1:8080/purview`
- Cato Management Twin: `http://127.0.0.1:8080/cato`
- FastAPI OpenAPI: `http://127.0.0.1:8080/docs`
- S4評価: `http://127.0.0.1:8080/compatibility/s4`

## 実装済み

### 共通Simulation Plane

- Canonical State Store（SQLAlchemy／SQLite・PostgreSQL）
- Scenario as Code、完全リセット、Synthetic Seed
- Fault Injection（401～503、429、Timeout、Delay、Invalid JSON、Response Lost）
- Transactional Outbox、監査、Correlation ID
- Evidence PackageとSHA-256完全性検査（同梱manifest基準、未署名）
- API Keyモード、Lab限定Permit
- Scenario resetはUI確認に加え、APIでも確認文字列と現在Scenarioの一致を要求
- HTML／JavaScript／CSSを`Cache-Control: no-store`で配信し、更新後の旧client asset混在を防止
- 公開仕様Corpus、Provider Profile、Known Gaps、S4自動判定

### Okta Admin Twin

- People、Groups、Applications、System Log、Rate Limits、Event Hooksの管理Surface
- Users／Groups／Group Members／Apps／Logs／Event Hooks API
- Link Header／Cursor Pagination
- Okta形式Error EnvelopeとRate-limit Header
- Event Hook verification、LogEvent風Payload、重複配送、順序逆転シナリオ
- 3秒Timeout、4xxは非再試行、5xx／Timeoutは最大1回再試行

### Freshservice Twin

- Ticket一覧・詳細相当、Workflow Automator、Webhook Delivery Surface
- Ticket CRUD、Private Note／Conversation、Custom Field、Dedupe Key
- Numeric status／priority wire values
- 15秒Timeout、2xx／3xx成功、3・5・9・17分後の最大4回再試行
- Response Lost後の業務キー照合と二重作成防止

### Microsoft Admin Twins

- Microsoft 365：Users、Groups、Licenses、Service Health、Message Center
- Entra：Users、Groups、Sign-in Logs、Risk、Directory Audit
- Intune：Managed Devices、Compliance、Audit
- Purview：Audit Query作成、`notStarted → running → succeeded`、Records Pagination
- Microsoft Graph風OData Envelope、`@odata.nextLink`、OData Error Envelope

### Cato Management Twin

- Topology、Sites、Socket／WAN、Metrics、Events、Audit Trail Surface
- GraphQLサブセット：`accountSnapshot`、`accountMetrics`、`eventsFeed`、`auditFeed`
- CONNECTED／DEGRADED／DISCONNECTEDのSynthetic Site状態
- Query別Synthetic Rate-limit Header

### UC-01 License Capacity Sentinel

- App_Cato／App_Box／App_ZoomのACTIVEメンバー数を集計
- XLSX／CSVライセンス台帳との比較
- 残率が厳密に5.000%未満でCritical
- 割当超過はShortage
- 同一状態のTicket重複抑止
- 回復時の既存Ticket解決

| 残率 | 判定 |
|---:|---|
| 5.001% | Normal |
| 5.000% | Normal |
| 4.999% | Critical |
| 0% | Critical |
| マイナス | Shortage |

## 最短起動（SQLite）

Python 3.12以上を使用します。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,browser]'
python -m playwright install chromium
cp .env.example .env

python -m nexus_admin_twin_lab init-db
python -m nexus_admin_twin_lab seed license-critical --force
python -m nexus_admin_twin_lab serve --host 127.0.0.1 --port 8080
```

## 全自動評価

```bash
bash scripts/run_evaluation.sh
```

個別実行：

```bash
PYTHONPATH=src python scripts/export_public_spec_contracts.py
PYTHONPATH=src python scripts/validate_contracts.py
PYTHONPATH=src python scripts/evaluate_s4.py
PYTHONPATH=src pytest --cov=nexus_admin_twin_lab --cov-report=term-missing
```

## Docker Compose

```bash
env -u DOCKER_HOST docker --context colima-nexus-admin-twin-lab compose \
  --env-file .env.colima up -d --build
```

- Admin Twin Lab: `http://localhost:8080/ui`
- NATS monitoring: `http://127.0.0.1:18222`
- PostgreSQL、Valkey、NATS client、app、publisherはinternal networkのみで、hostへ直接公開しません。
- `publisher`はPostgreSQL outboxを正本として、JetStream PubAck後にだけ送信済みへ更新します。
- ComposeではLicense Capacity SentinelのValkey Lockを有効化します。Lockはowner token、TTL、heartbeat、compare-and-deleteを使い、Valkey障害時のTicket mutationはfail closedです。
- ローカルUAT用Composeは`ATL_AUTH_MODE=disabled`が既定です。localhost外へ公開せず、共有環境ではAPI Key認証を有効化してください。

Microcksを追加する場合：

```bash
env -u DOCKER_HOST docker --context colima-nexus-admin-twin-lab compose \
  --env-file .env.colima -f compose.yaml -f compose.microcks.yaml up -d --build
sh scripts/microcks_import.sh
```

MicrocksはContract／軽量Mock Planeであり、Canonical Stateの正本にはしません。

Container Appに対するHost Chromium Gate：

```bash
.venv/bin/python scripts/container_browser_gate.py \
  --base-url http://127.0.0.1:8080 \
  --output-dir artifacts/colima/<timestamp>/container-browser
```

## 安全境界

- 実SaaS接続は不要で、既定ではSynthetic `.test` Dataだけを使用します。
- 本番Credentialを含みません。
- Live Conformanceは任意で、S4受入の必須条件ではありません。
- ベンダーロゴ、公式CSS、JavaScript、画像素材は複製していません。
- UIは情報構造と操作体系の互換を目標とし、ピクセル一致を主張しません。
- このコードだけを根拠に本番mutationを許可しないでください。本番接続は別Gateです。

## 文書

- [Public-Spec S4設計](docs/PUBLIC_SPEC_S4.md)
- [実装状況](docs/IMPLEMENTATION_STATUS.md)
- [アーキテクチャ](docs/ARCHITECTURE.md)
- [自動評価](docs/AUTOMATED_EVALUATION.md)
- [運用Runbook](docs/RUNBOOK.md)
- [セキュリティ境界](docs/SECURITY_BOUNDARIES.md)
- [既知制約](docs/KNOWN_LIMITATIONS.md)
- [要件トレーサビリティ](docs/TRACEABILITY.md)
- [v0.2計画との差分](docs/PLAN_DEVIATION_V0.4.md)

## License

Apache License 2.0。依存OSSは各プロジェクトのライセンスに従います。

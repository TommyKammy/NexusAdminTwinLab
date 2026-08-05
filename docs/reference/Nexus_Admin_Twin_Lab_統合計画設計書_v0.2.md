> [!WARNING]
> **旧計画資料・正本ではありません。** Live read-only conformanceを必須とする記述、および「社内利用を前提としOSS公開時に再審査する」という前提は失効しています。2026-08-05にSynthetic／public-spec-only RepositoryのApache-2.0公開を決定済みです。現行正本はリポジトリ直下の`README.md`、`docs/PUBLIC_SPEC_S4.md`、`docs/IMPLEMENTATION_STATUS.md`です。

---
title: Nexus Admin Twin Lab 統合計画設計書
version: 0.2
date: 2026-08-01
status: reviewed-plan
source_documents: 24
---

# Nexus Admin Twin Lab 統合計画設計書 v0.2

本ファイルは、個別管理される24文書を閲覧用に連結したものである。変更時の正本は
`Nexus_Admin_Twin_Lab_v0.2/`配下の個別Markdownとする。


---

<!-- BEGIN 00_README.md -->

---
title: Nexus Admin Twin Lab 文書一式
version: 0.2
date: 2026-08-01
status: reviewed-plan
owner: IT Infrastructure / Nexus Program
supersedes: 0.1
---

# Nexus Admin Twin Lab 文書一式

## 1. この文書群の目的

本パッケージは、Okta、Microsoft 365 / Entra / Purview、Freshservice、Cato、
Box、Zoom、Webカメラ等の管理操作を、本番へ直接接続せずに検証する
「Nexus Admin Twin Lab」の構想、実行計画、基本設計、運用設計をまとめた
正本である。

Admin Twin Labは、画面だけを似せるモックではない。以下を一体として再現する。

- 管理者向けUIとブラウザ操作
- REST、GraphQL、SCIM風API
- Webhook、Callback、イベントフィード
- 業務状態、非同期ジョブ、反映遅延
- 429、タイムアウト、重複通知、部分失敗
- Nexus Permit、Credential Lease、Audit、Evidence
- 実製品APIとのContract Drift検査

## 2. v0.2で確定した基本方針

1. **MicrocksをContract & Simulation Planeとして採用する。**
   OpenAPI、GraphQL、AsyncAPI等の契約管理、Baseline Mock、Webhook／Callback、
   Conformance Testを担当させる。
2. **Admin Twin Kernelを残す。**
   複数製品をまたぐ共有状態、非同期ジョブ、Scenario、Fault、Evidenceは、
   PostgreSQLを正本とする独自Kernelで実装する。
3. **Microcksを全状態の正本にはしない。**
   MicrocksのStateful Mockは、単一API内で閉じる軽量状態に限定する。
4. **Eclipse DittoはCato／Edge PhaseのPoC候補とする。**
   採用を先に確定せず、運用負荷とコード削減効果をGateで比較する。
5. **Eclipse BaSyxはAAS標準が必要な場合だけ評価する。**
   Webカメラ再起動だけを理由に導入しない。
6. **RedisではなくValkeyを使用する。**
   Idempotency、Lock、短期Cache用途に限定する。
7. **Freshservice公式SandboxはConformance Oracleとして併用する。**
   Enterprise契約で利用可能な場合も、複数SaaS連携とFailure Injectionは
   Admin Twin Labで検証する。
8. **Docker Composeから開始する。**
   k3s／Kubernetes移行は、同時利用、分離、可用性が必要になった時点で行う。

## 3. 初期ユースケース

| ID | ユースケース | 初期自律レベル | MVP順序 |
|---|---|---:|---:|
| UC-01 | グループ・ライセンス・アプリ割当の定期是正 | 自動 | 1 |
| UC-02 | 退職者のPurview監査ログ取得・証跡保全 | 自動 | 2 |
| UC-04 | Cato拠点障害の一次切り分け | 調査自動 | 3 |
| UC-05 | Webカメラ等の低リスク機器再起動 | 条件付き自動 | 4 |
| UC-03 | 不審サインイン調査 | 調査自動、変更手動 | 5 |

SmartHRとOktaのSCIM連携による退職者アカウント停止自体は既に自動化済みの
ため、初期対象には含めない。

## 4. 文書登録簿

| No. | 文書 | 目的 |
|---:|---|---|
| 00 | README | 文書体系と確定方針 |
| 01 | 構想書 | 背景、目的、価値、スコープ |
| 02 | ロードマップ | Phase、日程、Gate、Critical Path |
| 03 | プロジェクト計画書 | 体制、RACI、費用、品質、変更管理 |
| 04 | 基本アーキテクチャ設計 | Microcks統合後の全体構成 |
| 05 | 互換性・契約設計 | Contract ProfileとDrift管理 |
| 06 | 共通データ・イベント設計 | Canonical Model、Event、Evidence |
| 07 | Twin別設計 | 製品別の実装範囲と責務 |
| 08 | Scenario・Failure Twin設計 | Scenario as Codeと異常系 |
| 09 | セキュリティ・ガバナンス設計 | Trust Boundary、Permit、Secret |
| 10 | テスト・受入計画 | Contract、E2E、Browser、Chaos |
| 11 | 初期バックログ・WBS | Epic、Task、依存関係、見積 |
| 12 | ADR一覧 | アーキテクチャ決定と再検討条件 |
| 13 | 公式仕様・出典台帳 | 公式仕様、OSS版、参照日 |
| 14 | リポジトリ・フォルダ設計 | Monorepo、GitOps、CI |
| 15 | OSS採用評価・統合設計 | Microcks、Ditto、BaSyxの判断 |
| 16 | 運用・SRE設計 | SLO、監視、Backup、Patch、Incident |
| 17 | OSSライセンス・調達・供給網計画 | License、SBOM、署名、EOL |
| 18 | 移行・展開・撤退計画 | 導入、Cutover、Rollback、Exit |
| 19 | RAID・依存関係台帳 | Risk、Assumption、Issue、Dependency |
| 20 | 要件・成果物・テストトレーサビリティ | 要件から受入までの追跡 |
| 21 | 総点検報告書 | v0.1監査とv0.2是正結果 |
| 22 | Phase 0 Contract Discovery実行計画 | 実環境調査の手順と成果 |
| 23 | 変更履歴 | v0.1からの差分 |

## 5. 正本と更新ルール

- Git上のMarkdown、OpenAPI、GraphQL、AsyncAPI、Scenario YAMLを正本とする。
- Microcks UIで直接変更したContractは正本にしない。必ずGitへ還元する。
- Compatibility Profile、ADR、Source Registerを同一PRで更新する。
- Breaking Contract Driftが未解決の場合、関連Executorの本番リリースを停止する。
- 文書だけを更新し、コード／Scenario／Testを更新しない変更を禁止する。

## 6. 最初の承認事項

G0開始前に以下を承認する。

- Microcks 1.14.xをPoC基準版とすること
- Microcks用MongoDBを追加すること
- Async Minion／KafkaはMVPから除外すること
- ValkeyをIdempotency Storeに採用すること
- DittoとBaSyxを条件付き候補に留めること
- Freshservice公式Sandboxを利用可能性調査に含めること
- 2026年内の成果をUC-01 MVPに集中すること


<!-- END 00_README.md -->


---

<!-- BEGIN 01_構想書.md -->

---
title: Nexus Admin Twin Lab 構想書
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab 構想書

## 1. 背景

Nexus構想では、AIエージェントによる調査・判断支援と、決定論的Executorによる
API、Webhook、ブラウザ操作を組み合わせ、ITオペレーションを自動化する。

しかし、Okta、Microsoft 365、Cato等には、当社が自由に破壊的試験を行える
検証テナントがなく、Freshserviceの公式Sandboxも契約プラン、コピー対象、
本番と異なるID、外部SaaS連携などの制約を持つ。公式Sandboxが存在する製品も、
429、重複Webhook、順序逆転、部分成功、UI変化を任意に再現する用途には足りない。

本番で直接試験すると、次のリスクがある。

- ユーザー、グループ、ライセンス、ネットワーク設定の誤変更
- AI推論の誤りからの意図しない操作
- 再試行による二重処理
- ブラウザUI変更による誤クリック
- 障害時に初めて補償処理が動く状態
- 実データ、Secret、管理画面情報のLLM流入
- Permit、Kill switch、Evidenceが未検証のまま本番化

この問題を解決するため、管理SaaSの外部契約と業務状態を再現する
「Nexus Admin Twin Lab」を構築する。

## 2. ビジョン

> 本番と同じExecutorを、接続先とCredentialだけ切り替えて安全に試験できる、
> IT管理系サービスのSimulation Planeを社内に持つ。

Admin Twin Labは製品の代替品ではない。Nexusが使用する範囲だけを、
Contract、Behavior、Failure、UI Interactionの観点から再現する。

## 3. 解決する問題

| 問題 | Admin Twin Labの解決策 |
|---|---|
| 本番で異常系を作れない | Scenario as CodeとFault Injection |
| API仕様変更を事前検知できない | Microcks Contract ConformanceとDrift Test |
| UI自動化が脆弱 | Deterministic／Resilience Mode |
| 複数SaaSの状態を一貫して再現できない | Canonical State StoreとProvider Adapter |
| 監査・証跡が後付け | Audit-before-side-effectとEvidence Service |
| 公式Sandboxの機能差 | Conformance Oracleとして併用し、不足をTwinで補完 |

## 4. 目的

### 4.1 主目的

- Nexus Executorの本番投入前検証
- API-first／Browser-fallbackの比較検証
- Webhookと長時間非同期処理の検証
- 重複排除、Retry、Compensation、Human Handoffの検証
- Permit、Approval、Credential Lease、Kill switchのE2E検証
- 製品API／UI変更に対する回帰試験

### 4.2 副次目的

- ITオペレーターの訓練
- 新人、委託先、ベンダー向けの操作教育
- PoC、RFP、製品比較の実証環境
- Nexusデモ環境
- 事故シナリオの机上演習と再現

## 5. 対象ユースケース

| ID | ユースケース | 自動化内容 | 変更操作 |
|---|---|---|---|
| UC-01 | License Capacity Sentinel | Okta Group数と台帳を週次照合、5%未満で起票 | なし |
| UC-02 | Leaver Evidence Preservation | Okta非アクティブ検知、Purview 180日相当を保全 | なし |
| UC-03 | Suspicious Sign-in Investigator | Entra、Okta、Cato、Deviceを相関 | なし |
| UC-04 | Cato Site Triage | Snapshot、Metrics、Eventsを相関し一次判定 | なし |
| UC-05 | Edge Device Recovery | Allowlist機器を条件付き再起動、復旧確認 | あり |

## 6. スコープ

### 6.1 対象

- Contract artifactの作成・版管理
- MicrocksによるBaseline Mock、Webhook、Callback、Conformance Test
- Admin Twin Kernelによる共有状態、Async Job、Fault、Evidence
- Okta、Purview、Entra、Freshservice、Cato、Edge Deviceの限定Twin
- Product-neutral UIとCompatibility UI
- Nexus、Windmill、OPA、OpenBaoとの接続
- 公式環境への読み取り専用Conformance Test
- OSSの更新、License、SBOM、署名、脆弱性管理

### 6.2 対象外

- Okta、M365、Cato等の全機能再実装
- メール送受信、Teams会議、Boxファイル本体等の業務機能
- ベンダーのロゴ、CSS、JavaScript、画像素材の複製
- 非公開APIのReverse Engineering
- 実ユーザー情報の無加工コピー
- ラボから本番への変更経路
- AIへの恒久管理Credential付与
- Admin Twinを本番IAM、ITSM、SASEとして利用すること

## 7. OSS活用方針

### 7.1 採用

- Microcks：Contract & Simulation Plane
- PostgreSQL：Canonical State
- NATS JetStream：Internal Event Bus
- Valkey：Idempotency、Lock、短期Cache
- Keycloak：Lab Identity
- OpenBao：Secret、短期Credential
- OPA：Policy Decision
- SeaweedFS：S3互換Evidence Store
- Playwright：Browser Test
- Toxiproxy：Transport Fault

### 7.2 条件付き候補

- Eclipse Ditto：Cato／Edgeの状態管理PoC
- Eclipse BaSyx：AAS標準連携が業務要件になった場合

### 7.3 非採用または補助

- FIWARE：初期MVPには過剰。Knowledge Graph拡張時に再検討
- WireMock：単体／Integration Testの補助。Shared Labの中核にはしない
- DTaaS／OpenTwins：設計思想の参考に留める

## 8. 設計原則

1. Use-case Driven
2. Contract-first
3. Functional Fidelity First
4. One State, Multiple Interfaces
5. Production Isolation
6. Scenario as Code
7. Evidence by Default
8. Fail Closed
9. OSS Source of Truth in Git
10. No False Confidence
11. Reversible Adoption
12. Minimum Operational Footprint

## 9. 公式Sandboxとの関係

公式Sandboxは置き換えず、次の役割で併用する。

| 環境 | 役割 |
|---|---|
| Admin Twin Lab | 任意Fault、複数SaaS整合、AI／Executor回帰 |
| 公式Sandbox／Dev Tenant | 実製品に近い限定Conformance |
| Production Read-only | Schema／挙動の最終読み取り確認 |
| Production Mutation | 別Gate、別Credential、別承認 |

## 10. 価値測定

Phase 0で現行作業の時間と事故リスクをBaseline化する。

| KPI | 定義 | 目標 |
|---|---|---:|
| 手動License Check時間 | 月間実作業時間 | 80%以上削減 |
| Duplicate Ticket率 | 同一状態の重複起票 | 0% |
| Pre-production Defect | Labで発見した本番前不具合 | 継続計測 |
| Contract Drift検知時間 | 変更から検知まで | 30日以内 |
| Evidence完全率 | 必須Artifactを持つ実行 | 100% |
| Unsafe Mutation | Permit外操作 | 0件 |

## 11. 成功条件

### MVP

- UC-01がAPIとBrowserの両経路で動く
- 5%境界値、429、Page途中失敗、台帳不正を再現する
- Freshservice Ticketが重複しない
- MicrocksがProvider AdapterのContract Testを実行する
- UI、API、Webhookが同じCanonical Stateへ収束する
- Evidence Packageを生成する

### Program

- 5ユースケース中4件が受入済み
- 20種類以上のFailure Pattern
- 月次Contract Drift Test
- Mutation Executorは全てLab Gateを通過
- 運用責任、SLO、Backup、Patch、Exit Planが確立


<!-- END 01_構想書.md -->


---

<!-- BEGIN 02_ロードマップ.md -->

---
title: Nexus Admin Twin Lab ロードマップ
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab ロードマップ

## 1. 方針

基準日は2026年8月1日。2～3名の実装コアチームと製品SMEのスポット参加を
前提とする。日付よりGateを優先し、未達のまま次Phaseへ進めない。

## 2. 全体ロードマップ

```mermaid
gantt
    title Nexus Admin Twin Lab v0.2 Roadmap
    dateFormat YYYY-MM-DD
    axisFormat %Y-%m

    section Phase 0A OSS Validation
    Microcks PoC / Architecture Freeze       :p0a, 2026-08-03, 2w

    section Phase 0B Contract Discovery
    Contract Capture / Scope Freeze          :p0b, after p0a, 4w

    section Phase 1 Shared Foundation
    Kernel / Microcks / Scenario / Evidence  :p1, after p0b, 8w

    section Phase 2 UC-01 MVP
    Okta + Ledger + Freshservice             :p2, after p1, 9w
    UAT / Conformance / Hardening             :p2b, after p2, 3w

    section Phase 3 UC-02
    Purview Audit Twin / Evidence             :p3, 2027-02-01, 10w

    section Phase 4 UC-04
    Cato Twin / Ditto Decision PoC            :p4, 2027-04-12, 9w

    section Phase 5 UC-05
    Edge Device / Conditional Mutation        :p5, 2027-06-14, 8w

    section Phase 6 UC-03
    Sign-in Investigator                      :p6, 2027-08-09, 8w

    section Phase 7 Operations
    Drift / SRE / Handover                     :p7, 2027-10-04, 6w
```

## 3. PhaseとGate

| Phase | 期間 | 主要成果 | Gate |
|---|---:|---|---|
| 0A | 2週 | Microcks PoC、責務境界、OSS BOM | G0A |
| 0B | 4週 | Contract Catalog、UI Map、Data Dictionary | G0B |
| 1 | 8週 | Shared Lab Alpha | G1 |
| 2 | 12週 | UC-01 MVP | G2 |
| 3 | 10週 | UC-02 MVP | G3 |
| 4 | 9週 | UC-04 MVP、Ditto採否 | G4 |
| 5 | 8週 | UC-05 MVP、BaSyx採否 | G5 |
| 6 | 8週 | UC-03 MVP | G6 |
| 7 | 6週 | 運用引継ぎ | G7 |

## 4. Phase 0A：OSS Architecture Validation

### 目的

Microcksの採用可否と責務境界を、文書だけでなく動作PoCで確定する。

### PoC対象

- OpenAPI REST Mock
- GraphQL Mock
- Stateful Mockの限界
- OpenAPI Webhook／Callback
- Custom AdapterへのConformance Test
- Git Import／CLI
- Microcks Uber／Testcontainers
- Regular Distribution＋MongoDB＋外部Keycloak
- Version pinとBackup

### G0A判定

- MicrocksがUC-01契約の70%以上をカバー
- Shared StateはKernelへ外出しできる
- Gitを正本にできる
- MongoDB追加の運用負荷を受容可能
- Critical License／Security懸念なし
- Async Minion／KafkaをMVPから外せる

不合格時は、MicrocksをContract Test専用に縮小し、Provider Adapterを全て自作する。

## 5. Phase 0B：Contract Discovery

### 活動

- 5ユースケースのAs-Is／To-Be
- 本番読み取りAPIによるSample取得
- 管理画面の操作録画とARIA／DOM Map
- 認証、Scope、Rate Limit、Pagination、Error
- Webhook署名、再送、Event ID
- Synthetic Data設計
- Freshservice公式Sandboxの利用可否
- Box／Zoom／CatoのLicense定義確認
- Contract Profile v1

### G0B判定

- UC-01の入出力、境界値、失敗が凍結
- 未確定仕様にOwnerと期限がある
- 本番データ持込なしで開発可能
- MVP外APIがBacklogへ分離

## 6. Phase 1：Shared Foundation

### 成果

- Microcks Regular Distribution
- MongoDB
- Admin Twin Kernel／PostgreSQL
- NATS JetStream
- Valkey
- Keycloak
- OpenBao／OPA
- Scenario Controller
- Fault Injection
- Evidence Store
- API Gateway
- OpenTelemetry

### G1判定

- `docker compose up`で再現
- GitからContractをImport
- Scenario Reset 5分以内
- 429、500、Timeout、Duplicate Webhookを発生可能
- Audit-before-side-effect
- Production Egressが構造的に拒否
- Backup／Restore Smoke Test合格

## 7. Phase 2：UC-01 MVP

### 対象

- App_Cato、App_Box、App_Zoom
- Okta Group Member
- XLSX／CSV License Ledger
- Active User Count
- 必須：5%未満Critical、Shortage
- 任意：10%以下Early Warning（初期は無効）
- Freshservice Ticket／Note／Dedupe
- Evidence

### G2判定

- 1,000 Identity、複数Pageを処理
- 5.0%ちょうどはCriticalではなく、5%未満をCriticalとする
- Early Warningを有効化する場合だけ10%以下をWarningとする
- Page途中失敗時に不完全値を使わない
- 同じCritical状態でTicket 1件
- 状態変化は既存Ticketへ追記
- Microcks Contract Test合格
- 実Okta読み取りConformance合格
- 週次本番Read-only Pilotの承認

## 8. Phase 3：UC-02

- Okta deactivation event
- Purview Audit Query
- Query status polling
- Records pagination
- 180日相当Large Dataset
- JSONL／CSV／Manifest／SHA-256
- Partial resultと欠落期間

G3では、重複EventでQuery 1件、不完全結果を成功扱いしないことを必須とする。

## 9. Phase 4：UC-04とDitto Gate

### Ditto PoC

同一Cato Site Modelを次の2方式で実装し比較する。

1. Admin Twin Kernelのみ
2. Eclipse Ditto＋Adapter

### 採用条件

- Site／WAN／Socket状態コードを30%以上削減
- NATS／Evidenceとの統合が単純
- 追加運用が月4時間以内
- Backup／Restoreが実証可能
- API互換層の複雑化が増えない

条件未達ならDittoを採用しない。

## 10. Phase 5：UC-05とBaSyx Gate

BaSyxはAAS／Submodel interoperabilityが正式要件になった場合のみPoCする。
単なる再起動UIのためには導入しない。

G5では、Allowlist、Permit、Cooldown、Daily Limit、Pre/Post Check、Kill switch、
二重再起動防止を必須とする。

## 11. Phase 6：UC-03

- Entra Sign-in／Risk
- Okta System Log
- Cato egress IP
- Device Inventory
- Facts／Inference／Confidence／Missing Evidence
- Freshservice Incident

自動アカウント停止は対象外とする。

## 12. Phase 7：運用化

- 月次Contract Drift
- OSS Patch／CVE運用
- SLO Dashboard
- Restore Test
- Runbook
- On-call／Escalation
- Training
- Capacity Review
- Exit／Rebuild演習

## 13. Critical Path

```text
Microcks責務確定
→ UC-01 Contract確定
→ Canonical Identity/Group
→ Okta Adapter
→ Ledger Validation
→ Freshservice Dedupe
→ Evidence
→ Conformance
→ Read-only Pilot
```

## 14. 予備期間

各Phaseの末尾に15%のContingencyを内包する。次の要因は日程変更対象とする。

- API権限取得遅延
- 公式Sandbox／Dev Tenant取得遅延
- Contractが公開仕様と実環境で不一致
- OSS重大CVE
- SMEレビュー不足
- 年末年始の受入体制


<!-- END 02_ロードマップ.md -->


---

<!-- BEGIN 03_プロジェクト計画書.md -->

---
title: Nexus Admin Twin Lab プロジェクト計画書
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab プロジェクト計画書

## 1. Project Charter

| 項目 | 内容 |
|---|---|
| 名称 | Nexus Admin Twin Lab |
| Sponsor | ITインフラ責任者／Nexus Steering |
| Product Owner | Nexus Product Owner |
| 開始 | 2026年8月3日想定 |
| MVP | License Capacity Sentinel |
| Repository | `workspace/src/nexus-2026/admin-twin-lab/` |
| 開発方式 | Contract-first、AI支援、2週Sprint |
| 完了 | 4ユースケース受入＋運用引継ぎ |

## 2. Business Outcome

- 週次License確認の手作業と見落としを削減
- 本番投入前にAPI、Webhook、UI、Faultを検証
- Nexusの変更操作に統一された安全Gateを設ける
- 製品仕様変更を月次検知
- Evidenceを標準化

## 3. Deliverables

| ID | Deliverable | Owner | Acceptance |
|---|---|---|---|
| D-01 | Contract Catalog | Architect | SME署名、Version、Known Gap |
| D-02 | Shared Lab Platform | Platform Lead | G1基準 |
| D-03 | UC-01 MVP | Product Owner | G2 UAT |
| D-04 | UC-02 MVP | M365 SME | G3 UAT |
| D-05 | UC-04 MVP | Network SME | G4 UAT |
| D-06 | UC-05 MVP | Device Owner | G5 UAT |
| D-07 | UC-03 MVP | Security Ops | G6 UAT |
| D-08 | Operations Pack | SRE | G7 |
| D-09 | OSS Compliance Pack | Security／Procurement | License Gate |

## 4. 組織とRACI

### 4.1 役割

| 役割 | 目安FTE | 主責任 |
|---|---:|---|
| Sponsor | 0.1 | 方針、予算、Risk Acceptance |
| Product Owner | 0.3 | Priority、Scope、UAT |
| Principal Architect | 0.5 | Architecture、ADR、Contract |
| Backend/Twin Engineer | 1.0～2.0 | Kernel、Adapter、Scenario |
| Frontend/Browser Engineer | 0.5 | UI、Playwright |
| QA/SRE | 0.5 | Test、CI、SLO、Backup |
| Security Reviewer | 0.2 | Threat、Permit、Supply Chain |
| Product SME | Spot | 実仕様、Known Gap、受入 |

### 4.2 RACI

| 活動 | Sponsor | PO | Architect | Engineer | QA/SRE | Security | SME |
|---|---|---|---|---|---|---|---|
| Scope承認 | A | R | C | I | I | C | C |
| Contract確定 | I | A | R | C | C | C | R |
| Architecture | I | C | A/R | C | C | C | I |
| OSS採用 | A | C | R | C | C | R | I |
| Code／Test | I | C | C | R | R | C | C |
| UAT | I | A/R | C | C | R | C | R |
| Production Pilot | A | R | C | C | C | R | C |
| 運用引継ぎ | A | C | C | C | R | C | C |

## 5. Delivery Model

- 2週間Sprint
- Trunk-basedまたは短命Branch
- Contract、Code、Test、Docsを同一PR
- Product DemoをSprint末に実施
- Working Softwareを必須とし、文書だけのSprintを作らない

### Definition of Done

- Contract artifact更新
- Unit／Schema／Integration／E2E合格
- Failure Caseを最低1件追加
- Evidence生成
- Security Scan合格
- Runbook更新
- Known Gap更新
- Product Owner Demo承認

## 6. 会議体と報告

| 会議 | 頻度 | 成果 |
|---|---|---|
| Delivery Sync | 週次 | Status、Blocker、次週 |
| Architecture Review | 隔週 | ADR、Contract、OSS Decision |
| Product Demo | 2週 | UAT Feedback |
| Security Gate | Phase末 | Threat、Egress、Secret、SBOM |
| Steering | 月次 | Scope、Cost、Risk、Benefit |

Status Reportは、Scope、Schedule、Cost、Quality、Risk、Decision、Benefitを
1ページで報告する。

## 7. Resource／Cost Plan

### 7.1 工数レンジ

| 範囲 | 計画レンジ |
|---|---:|
| G0A～G0B | 4～6人月 |
| G1 Shared Foundation | 6～9人月 |
| G2 UC-01 MVP | 8～11人月 |
| G0～G2合計 | 18～26人月 |
| Full Program G0～G7 | 45～60人月 |

これはAI支援開発を含む初期Planning Rangeであり、G0B後にBottom-up見積へ更新する。

### 7.2 Infrastructure Sizing Assumption

Shared Lab初期値：

- 8～12 vCPU
- 32～48GB RAM
- 500GB以上のSSD
- Evidence増加量はPhase 0で測定
- Ditto導入時は追加2～4 vCPU、4～8GB RAMを暫定確保

### 7.3 Cost Categories

- Internal／External人件費
- Compute、Storage、Backup
- CI Runner
- 公式Dev Tenant／追加License
- Security Review
- OSS Support契約の要否
- 運用保守

## 8. Assumption

- Nexus Governance API、OPA、OpenBao、Windmillの基本方針は維持される
- 本番APIへの読み取り専用アクセスを取得できる
- Synthetic Dataで開発できる
- Freshservice Ticket APIが利用可能
- 2026年内の主成果をUC-01に集中できる
- Product SMEがGateレビューに参加する

Assumptionが崩れた場合はRAID台帳でIssueへ昇格する。

## 9. Dependency

- Okta API Scope／Token
- Microsoft Graph Audit権限
- Cato API KeyとAccount ID
- Freshservice API／Sandbox契約
- License Ledger Owner
- Lab Infrastructure
- Nexus Target Registry
- Security Review

## 10. Change Control

Architecture Review承認が必要：

- 新たなProduction接続
- Mutation Scope追加
- Secret保管方式変更
- OSS License変更
- Canonical Model破壊的変更
- Evidence保持変更
- Ditto／BaSyx採用
- Microcks Async Minion／Kafka追加

Scope Changeは、Benefit、Cost、Schedule、Risk、Exit impactを記載する。

## 11. Quality Plan

優先順位：Safety > Reproducibility > Contract Fidelity > Auditability > Operability > Visual Fidelity。

必須Gate：

- Unit
- Schema
- Microcks Contract
- Integration
- E2E
- Browser
- Fault
- Security
- Backup／Restore
- Evidence Integrity

## 12. Communication／Adoption

- Product SME向けContract Workshop
- Operator向けデモ
- Security向けThreat Review
- Steering向けBenefit Dashboard
- Runbook演習
- 公式SandboxとTwinの使い分け教育

## 13. Benefit Realization

Phase 0で手動作業時間、起票件数、見落とし、API変更対応時間をBaseline化し、
G2、G4、G7で効果を再測定する。Benefit OwnerはProduct Ownerとする。

## 14. Completion Criteria

- 4ユースケース受入
- Mutation Use Case 1件以上
- 月次Drift Test
- SLO／Backup／Patch運用
- OSS Compliance Pack
- OwnerとOn-call確定
- Exit／Rebuild演習合格
- Known Gap公開


<!-- END 03_プロジェクト計画書.md -->


---

<!-- BEGIN 04_基本アーキテクチャ設計.md -->

---
title: Nexus Admin Twin Lab 基本アーキテクチャ設計
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab 基本アーキテクチャ設計

## 1. Architecture Decision Summary

- MicrocksはContract & Simulation Plane
- Admin Twin KernelはBehavior Plane
- PostgreSQLがCanonical Stateの正本
- Microcks内部State Storeは単一Mock内の軽量用途
- NATSはKernel Event Bus
- Microcks Async Minion／KafkaはMVPで導入しない
- Provider UIはReact／TypeScriptで自作
- API GatewayがMicrocks MockとCustom Adapterを振り分ける

## 2. 論理アーキテクチャ

```mermaid
flowchart LR
    OP[Operator / Reviewer] --> W[Windmill Operations Plane]
    AI[AI Investigator] --> G[Nexus Governance API]
    W --> G

    G --> OPA[OPA]
    G --> AP[Approval]
    G --> CL[Credential Lease]
    G --> AU[Nexus Audit]
    G --> EX[Executor Workers]

    EX --> GW[Lab API Gateway]
    EX --> BW[Playwright Worker]

    subgraph CP[Contract & Simulation Plane]
      MC[Microcks]
      MDB[(Microcks MongoDB)]
      MC --> MDB
    end

    subgraph BP[Behavior Plane]
      AD[Provider Adapters]
      K[Admin Twin Kernel]
      PG[(PostgreSQL)]
      N[NATS JetStream]
      VK[Valkey]
      SC[Scenario Controller]
      FI[Fault Injection]
      K --> PG
      K --> N
      K --> VK
      SC --> K
      FI --> GW
    end

    subgraph XP[Experience Plane]
      UI[Admin Twin UIs]
      CON[Scenario / Evidence Console]
    end

    GW --> MC
    GW --> AD
    AD --> K
    BW --> UI
    UI --> AD
    CON --> SC

    MC -. conformance tests .-> AD
    MC -. baseline mocks .-> GW
    N --> WD[Webhook Dispatcher]
    WD --> G

    AU --> ES[(SeaweedFS Evidence Store)]
    EX --> ES
    K --> ES

    KC[Keycloak] --> MC
    KC --> UI
    OB[OpenBao] --> G
```

## 3. Plane別責務

### 3.1 Contract & Simulation Plane：Microcks

担当：

- OpenAPI／GraphQL／AsyncAPI等のCatalog
- Examples／Fixture
- Baseline Mock
- 軽量Stateful Mock
- Delay
- OpenAPI Webhook／Callback
- Contract Conformance Test
- API Version／Drift Result

担当しない：

- 複数Provider共通状態
- 長時間業務Jobの正本
- Nexus Permit
- Evidence正本
- 複雑なFault Orchestration

### 3.2 Behavior Plane：Admin Twin Kernel

- Canonical State
- Cross-provider State Transition
- SCIM反映遅延
- Async Job
- Idempotency
- Scenario
- Fault State
- Webhook Event生成
- Evidence Metadata

### 3.3 Provider Adapter

- Okta／Graph／Freshservice／Cato形式へ変換
- Provider Error
- Pagination
- Authentication Emulation
- Header
- UIとAPIの共通Backend

### 3.4 Experience Plane

- Neutral UI
- Compatibility UI
- Scenario Console
- Webhook Inspector
- Evidence Viewer
- Contract Drift Dashboard

### 3.5 Governance Plane

- Policy
- Approval
- Permit
- Credential Lease
- Audit-before-side-effect
- Kill switch

## 4. Runtime Routing

各OperationはCompatibility ProfileでRuntime Modeを指定する。

```yaml
operation:
  contractId: OKTA-GROUP-LIST-USERS-001
  runtimeMode: custom-adapter
  mockFallback: microcks
  conformanceProvider: microcks
  stateOwner: admin-twin-kernel
```

Runtime Mode：

| Mode | 用途 |
|---|---|
| `microcks-static` | Schema／Example中心 |
| `microcks-stateful` | 単一API内の軽量Key/Value状態 |
| `custom-adapter` | Canonical State、複雑な状態遷移 |
| `browser-only` | API非提供のUI操作 |
| `hybrid` | API＋Browser同一状態 |

## 5. Product Request Flow

```mermaid
sequenceDiagram
    participant NX as Nexus Executor
    participant GW as API Gateway
    participant AD as Provider Adapter
    participant K as Twin Kernel
    participant MC as Microcks
    participant EV as Evidence

    NX->>GW: Provider-compatible request
    GW->>AD: Route by Contract Profile
    AD->>K: Canonical command/query
    K-->>AD: State/result
    AD-->>NX: Provider-compatible response
    NX->>EV: Transcript/result
    MC->>AD: Scheduled conformance test
    AD-->>MC: Response under test
```

## 6. Data Ownership

| Data | Owner |
|---|---|
| Contract／Example／Test definition | Git |
| Microcks Catalog／Test Result | Microcks MongoDB |
| Identity／Group／Ticket／Site State | PostgreSQL |
| Event Stream | NATS JetStream |
| Lock／Idempotency | Valkey |
| Secret | OpenBao |
| Evidence Object | SeaweedFS |
| Lab User／Client | Keycloak |

## 7. Microcks Deployment

### Local／CI

- Microcks Uber
- Microcks Testcontainers
- Ephemeral
- Contract PR Validation

### Shared Lab

- Regular Distribution
- Persistent MongoDB
- External Keycloak client
- Git Importer／CLI
- Version and image digest pin

### Deferred

- Async Minion
- Kafka
- Microcks Operator

AsyncAPI Broker simulationが必要になった時点でADRを追加する。

## 8. Network Zones

```mermaid
flowchart TB
    U[User Zone] --> NC[Nexus Control Zone]
    NC --> LAB[Admin Twin Lab Zone]
    LAB --> STORE[Lab Data Zone]
    CONF[Conformance Zone] --> PROD[Production SaaS]
    LAB -. Default Deny .-> PROD
    NC -. Separately Approved .-> CONF
```

### Rules

- Lab ZoneからProduction DomainへのEgress禁止
- ConformanceはRead-only Credential
- Production Mutation PipelineとSecretを完全分離
- Lab AudienceとProd Audienceを分離
- FQDN、Certificate、UI Bannerで環境を明示

## 9. 推奨Technology

| 領域 | Technology |
|---|---|
| Contract／Mock／Test | Microcks 1.14.x baseline |
| Frontend | React + TypeScript |
| Adapter／Kernel | FastAPI + Python |
| GraphQL Adapter | Strawberry GraphQL |
| State | PostgreSQL |
| Event | NATS JetStream |
| Cache／Lock | Valkey |
| Contract Catalog DB | MongoDB（Microcks） |
| Object Store | SeaweedFS S3 |
| Identity | Keycloak |
| Secret | OpenBao |
| Policy | OPA |
| Gateway | Traefik |
| Browser | Playwright |
| Transport Fault | Toxiproxy |
| Observability | OpenTelemetry + Prometheus/Loki/Grafana |
| Deployment | Docker Compose → k3s |

## 10. Optional Digital Twin Platforms

### Eclipse Ditto

Cato Site／Socket／WANとEdge DeviceでPoCする。SaaS管理オブジェクト全体には使わない。

### Eclipse BaSyx

AAS準拠、Submodel交換、産業設備との標準連携が必要な場合のみ評価する。

## 11. Availability／Capacity

初期SLO：95%。Scenario Reset 5分以内、API p95 500ms未満（Fault除外）、
RPO 24時間、RTO 4時間。

## 12. Rebuild Principle

Git上のContract、Scenario、Migration、Configurationから環境を再構築できることを
Backup以上に重視する。Microcks UIやDBだけに存在する設定を禁止する。


<!-- END 04_基本アーキテクチャ設計.md -->


---

<!-- BEGIN 05_互換性・契約設計.md -->

---
title: Nexus Admin Twin Lab 互換性・契約設計
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab 互換性・契約設計

## 1. Contract-first方針

Nexusが観測する外部契約を正本とし、製品全体の模倣を目的にしない。
Contract artifactはGitで管理し、Microcksへ自動Importする。

## 2. Contract Source of Truth

| Artifact | 正本 | Runtime |
|---|---|---|
| OpenAPI | Git | Microcks／Adapter |
| GraphQL SDL | Git | Microcks／Cato Adapter |
| AsyncAPI | Git | Microcks（必要時）／NATS Adapter |
| Webhook Schema | Git | Microcks／Dispatcher |
| UI Interaction Map | Git | Playwright |
| Compatibility Profile | Git | Gateway／Test Pipeline |
| Sample Response | Git、値をマスク | Microcks |

Microcks UIでの変更は実験に限り、PRへExport／反映するまで正本扱いしない。

## 3. Compatibility Profile

```yaml
profile:
  id: okta-oie-2026-v1
  provider: okta
  capturedAt: 2026-08-01
  sourceVersion: observed-and-official
  status: approved
  operations:
    - contractId: OKTA-GROUP-LIST-USERS-001
      runtimeMode: custom-adapter
      conformance: microcks
      stateOwner: admin-twin-kernel
  fidelity:
    schema: C4
    behavior: C3
    failure: C3
    ui: U2
  knownGaps:
    - complete admin role model
```

## 4. Fidelity Level

### API

| Level | 定義 |
|---|---|
| C0 | Dummy response |
| C1 | Schema、Status、主要Header |
| C2 | State、Pagination、Audit side effect |
| C3 | Rate limit、Delay、Duplicate、Partial |
| C4 | 公式環境との自動Conformance合格 |

### UI

| Level | 定義 |
|---|---|
| U0 | Static |
| U1 | Navigation |
| U2 | Search、List、Detail、Confirm、Async |
| U3 | Session、Error、Productionに近い語彙 |
| U4 | 公式UIとの定期Interaction Test |

## 5. Microcks利用境界

### Microcksへ任せる

- Artifact Catalog
- Example merge
- Baseline Mock
- Script dispatcherを使う限定Stateful Mock
- Delay
- OpenAPI Webhook／Callback
- Contract Test
- Test Result履歴

### Custom Adapterへ任せる

- 複数Provider共通状態
- 大量Entity
- Cross-page mutation
- 長時間Job
- Complex retry／compensation
- Exact provider-specific behavior
- UIとAPIの共通状態

## 6. Contract Lifecycle

```text
Discovered
→ Drafted
→ Fixture Validated
→ SME Reviewed
→ Approved
→ Imported to Microcks
→ Adapter Conformance
→ Official Read-only Conformance
→ Active
→ Drifted
→ Remediated / Deprecated
```

## 7. Contract Catalog必須項目

| 項目 | 内容 |
|---|---|
| Contract ID | Provider-Capability-Sequence |
| Use Case | UC ID |
| Official Source | URL、参照日 |
| Observed Source | Masked capture ID |
| Method／Operation | REST／GraphQL／Webhook |
| Auth | Scope、Header、Audience |
| Request／Response | Schema |
| Pagination | Link、nextLink、cursor等 |
| Rate Limit | Bucket、Header、Retry |
| Error | Code、Body、Retryable |
| Side Effect | State／Audit／Webhook |
| Runtime Mode | Microcks／Adapter／Browser |
| Fidelity | C/U Level |
| Known Gap | 未再現 |
| Owner／Review date | SME |

## 8. Pagination

- Okta Link Header
- Microsoft `@odata.nextLink`
- Freshservice Page
- Cato GraphQL Cursor／Marker
- Duplicate across page
- Empty intermediate page
- Page途中429
- Cursor expiration
- Item change during scan

UC-01はPage 2以降を必須Testとする。

## 9. Rate Limit／Delay

Microcks DelayはResponse latencyのBaselineに使用し、Provider固有Rate Limitは
Adapter／Fault Engineで制御する。Limit、Remaining、Reset、Retry-After等を
Compatibility Profileへ記録する。

## 10. Error Model

Canonical ErrorをProvider形式へ変換する。

```json
{
  "error_id": "err-uuid",
  "provider": "okta",
  "http_status": 429,
  "provider_code": "E0000047",
  "category": "rate_limited",
  "retryable": true,
  "retry_after_seconds": 30,
  "correlation_id": "corr-uuid"
}
```

## 11. Webhook／Callback

- OpenAPI Webhook：初期Requestに依存しないEvent stream
- OpenAPI Callback：初期Requestに紐づく長時間処理
- Business Event IDとDelivery IDを分離
- Duplicate、Delay、Out-of-order、Signature mismatch
- Endpoint 4xx／5xx、Retry、Dead Letter

MicrocksはContract levelの送信を担当し、複数ProviderをまたぐSequenceは
Scenario Controllerが制御する。

## 12. UI Interaction Contract

Locator優先順：Role、Accessible Name、Label、`data-testid`、Text、CSS/XPath。

Neutral Modeを標準とし、Compatibility Modeは社内Browser試験に限定する。

## 13. Drift Detection

比較対象：

- OpenAPI／GraphQL Schema
- Required／optional
- Enum／Nullability
- Error
- Pagination／Header
- Rate Limit
- Webhook
- UI Critical Path

分類：Non-breaking、Potentially breaking、Breaking、Unknown。
BreakingではProfileを`degraded`にし、本番Release Gateを閉じる。

## 14. Conformance Environment

- Read-only
- 専用Service Principal
- 最小Scope
- 件数上限
- 値を保存せずSchema比較
- ResponseはMask／Hash
- Production CredentialをLabへ置かない
- Freshservice公式Sandboxが使える場合はSandboxもProvider endpointとして登録

## 15. Deprecation

Contractは最低1版前を保持し、Adapterが複数Profileを一時サポートできるようにする。
削除には、利用Executorゼロ、Migration完了、Evidence保持確認を必要とする。


<!-- END 05_互換性・契約設計.md -->


---

<!-- BEGIN 06_共通データ・イベント設計.md -->

---
title: Nexus Admin Twin Lab 共通データ・イベント設計
version: 0.2
date: 2026-08-01
status: reviewed-design
---

# Nexus Admin Twin Lab 共通データ・イベント設計

## 1. 目的

製品固有のAPIレスポンスを業務ロジックへ直接結合すると、Okta、Microsoft、
Cato、Freshserviceの仕様変更がNexus Workflow全体へ波及する。本設計では
Admin Twin KernelのCanonical Modelを業務状態の正本とし、Microcksまたは
Provider Adapterが製品互換形式へ変換する。

Microcksが保持するExample、Mock Dictionary、軽量StateはContract再現に限定し、
複数製品間の整合性、長時間ジョブ、Evidence、業務履歴の正本にはしない。

## 2. データ所有権

| データ | 正本 | Microcksの役割 |
|---|---|---|
| API／Webhook Schema | Git上のContract | Import、Mock、Test |
| API Example | Git上のFixture | Mock応答に利用 |
| Identity／Group状態 | PostgreSQL | Provider形式へ投影 |
| License台帳 | Versioned XLSX/CSV＋PostgreSQL | API契約のみ模擬 |
| Ticket状態 | PostgreSQL | Freshservice互換Facade |
| Purview Query Job | PostgreSQL | Graph API契約の入口 |
| Scenario／Fault | Git＋PostgreSQL実行履歴 | 指定応答・Callback補助 |
| Idempotency／Lock | Valkey | 使用しない |
| Event Stream | NATS JetStream | Webhook／AsyncAPIの契約検証 |
| Evidence Object | S3互換Store | Contract Test結果を登録 |
| Microcks Catalog | MongoDB | Microcks内部管理 |

## 3. 主要エンティティ

### 3.1 Identity

```yaml
identity:
  id: idn-0001
  employee_id: E000123
  display_name: Test User 123
  primary_email: user123@example.test
  status: active
  department: IT
  company: Example Pharma A
  provider_ids:
    okta: 00u-example
    entra: 11111111-1111-1111-1111-111111111111
    cato: '3456'
    box: '9876'
    zoom: abc-example
```

### 3.2 Group／Application Assignment

```yaml
group:
  id: grp-0001
  name: App_Cato
  type: application_assignment
  status: active
  member_ids:
    - idn-0001
  provider_ids:
    okta: 00g-example
```

### 3.3 License Entitlement

```yaml
license_entitlement:
  id: lic-cato-sdp
  system_id: cato
  okta_group: App_Cato
  sku: CATO_SDP_USER
  counting_rule: active_group_member
  purchased_quantity: 500
  warning_enabled: false
  warning_threshold_percent: 10
  critical_threshold_percent: 5
  valid_from: 2026-04-01
  valid_to: 2027-03-31
  owner: IT Infrastructure
  source_version: sha256:example
  last_confirmed_at: 2026-07-31T00:00:00Z
```

### 3.4 License Snapshot

```yaml
license_snapshot:
  id: lss-uuid
  system_id: cato
  captured_at: 2026-08-03T00:00:00Z
  purchased: 500
  okta_group_members_total: 482
  okta_assigned_active: 478
  provider_provisioned: null
  remaining: 22
  remaining_percent: 4.4
  severity: critical
  completeness: complete
  source_versions:
    ledger: sha256:example
    okta_contract: okta-2026-v1
```

### 3.5 Ticket

```yaml
ticket:
  id: tkt-1001
  provider: freshservice
  subject: '[License] Cato残数5%未満'
  status: open
  priority: high
  dedupe_key: license:cato:critical:contract-2026
  evidence_links:
    - evidence://evd-uuid
```

### 3.6 Operation Job

```yaml
operation_job:
  id: job-uuid
  type: purview_audit_query
  provider_job_id: qry-uuid
  status: running
  progress_percent: 45
  requested_range:
    start: 2026-02-01T00:00:00Z
    end: 2026-07-31T23:59:59Z
  created_at: 2026-08-01T01:00:00Z
  completed_at: null
  completeness: unknown
  error: null
```

### 3.7 Network Site／Interface

```yaml
network_site:
  id: site-maebashi
  name: Maebashi
  status: connected
  observed_at: 2026-08-01T02:00:00Z
  data_freshness_seconds: 20
  socket_status: operational
  pop: Tokyo
  interfaces:
    - id: wan1
      role: primary
      status: connected
      packet_loss_percent: 0.1
      latency_ms: 18
      jitter_ms: 2
```

### 3.8 Sign-in Evidence

```yaml
sign_in_event:
  id: sie-uuid
  identity_id: idn-0001
  occurred_at: 2026-08-01T04:00:00Z
  result: success
  ip_address: 192.0.2.10
  location: JP
  device_trust: managed
  mfa_result: success
  conditional_access: success
  risk_level: medium
  source_system: entra
```

### 3.9 Edge Device

```yaml
edge_device:
  id: camera-001
  type: web_camera
  status: degraded
  management_adapter: browser
  allowlisted_operations:
    - health
    - reboot
  cooldown_minutes: 60
  daily_reboot_limit: 2
```

## 4. IDと時刻

- Canonical IDはUUIDまたは内部で一意な安定IDとする。
- Provider IDを主キーにせず、Mapping Tableで履歴管理する。
- SyntheticとConformanceデータの名前空間を分離する。
- すべての保存時刻はUTC、UI表示はAsia/Tokyoを既定とする。
- ProviderのEvent Time、Ingest Time、Processed Timeを別項目で保持する。
- Virtual Clock利用時もReal Clockを監査用に併記する。

## 5. データベース概念

```mermaid
erDiagram
    IDENTITY ||--o{ PROVIDER_IDENTITY : maps
    IDENTITY ||--o{ GROUP_MEMBER : belongs
    GROUP ||--o{ GROUP_MEMBER : contains
    GROUP ||--o{ PROVIDER_GROUP : maps
    LICENSE_ENTITLEMENT ||--o{ LICENSE_SNAPSHOT : measures
    TICKET ||--o{ TICKET_EVENT : has
    OPERATION_JOB ||--o{ AUDIT_RECORD : produces
    NETWORK_SITE ||--o{ NETWORK_INTERFACE : contains
    SCENARIO ||--o{ SCENARIO_RUN : executes
    SCENARIO_RUN ||--o{ FAULT_RULE_RUN : applies
    SCENARIO_RUN ||--o{ EVIDENCE_OBJECT : creates
    CONTRACT_PROFILE ||--o{ CONTRACT_RESULT : validates
```

## 6. Event Envelope

Provider固有Webhookを内部イベントへ変換する際はCloudEvents互換のEnvelopeを
用いる。

```json
{
  "specversion": "1.0",
  "id": "evt-uuid",
  "type": "nexus.twin.identity.deactivated.v1",
  "source": "twin://okta",
  "subject": "identity/idn-0001",
  "time": "2026-08-01T00:00:00Z",
  "datacontenttype": "application/json",
  "scenario_run_id": "run-uuid",
  "correlation_id": "corr-uuid",
  "contract_profile": "okta-2026-v1",
  "data": {}
}
```

## 7. NATS Subject

```text
twin.okta.identity.deactivated.v1
twin.okta.group.membership.changed.v1
twin.purview.query.completed.v1
twin.entra.signin.risky.v1
twin.cato.site.disconnected.v1
twin.edge.device.health.changed.v1
twin.freshservice.ticket.updated.v1
lab.scenario.started.v1
lab.scenario.completed.v1
lab.fault.activated.v1
contract.drift.detected.v1
```

### Consumer方針

- Durable Consumerを使用する。
- Event IDにより重複排除する。
- 業務処理完了後にAckする。
- 最大再送後はDead Letter Subjectへ送る。
- ReplayはScenario Run IDを変えて実行する。

## 8. 冪等性・排他

### Idempotency Key

```text
<operation>:<provider>:<target>:<business-window-or-source-event>
```

例：

```text
license-alert:cato:critical:contract-2026
leaver-evidence:E000123:okta-event-123
edge-reboot:camera-001:2026-08-01T10
```

### Valkeyの用途

- Idempotency Key
- Distributed Lock
- Short-lived Rate State
- Browser Session Coordination

業務履歴はValkeyへ置かない。Valkey障害時はmutationをFail Closedとし、
読み取り処理はPostgreSQLの実行履歴で安全性を確認してから再開する。

## 9. Complete／Partial／Unknown

集計・調査結果には必ず完全性を付与する。

| 値 | 意味 | 下流動作 |
|---|---|---|
| complete | 必須Sourceをすべて取得 | 判定可能 |
| partial | 一部欠落を把握 | 原則Human Review |
| unknown | 件数・期間の完全性を証明できない | 判定禁止 |

UC-01では`partial`または`unknown`の件数から残ライセンスを算出してはならない。

## 10. Evidence Manifest

```json
{
  "evidence_id": "evd-uuid",
  "workflow": "license-capacity-sentinel",
  "run_id": "run-uuid",
  "contract_profiles": ["okta-2026-v1", "freshservice-2026-v1"],
  "started_at": "...",
  "completed_at": "...",
  "status": "succeeded",
  "completeness": "complete",
  "inputs": [],
  "outputs": [],
  "decisions": [],
  "api_calls": [],
  "browser_sessions": [],
  "microcks_test_results": [],
  "faults": [],
  "hash_algorithm": "SHA-256"
}
```

## 11. Synthetic Data

MVP Golden Dataset：

- Identity 1,000件
- Active 930、Inactive 50、Suspended 20
- App_Cato 478 Active Member
- App_Box 812 Active Member
- App_Zoom 901 Active Member
- 部門10、拠点8、会社4
- 同姓同名、メール変更、欠損属性、孤立Provider IDを含む
- ページ境界にInactive／欠損ユーザーを配置
- 台帳は正常、任意Warning 10%境界、必須Critical 5%境界、不足、期限切れ、重複SKUを用意

Synthetic Data GeneratorはSeedを受け取り、同一Seedで同一データを再生成する。
実在ドメイン、社員番号、氏名は使用しない。

## 12. Virtual Clock

- 現在時刻固定
- 任意時刻へJump
- 加速実行
- タイムゾーン指定
- Webhook遅延、Query完了、契約期限、Cooldownを追従
- Clock変更はScenario監査へ記録

## 13. Retention

| データ | 既定保持 | 削除方法 |
|---|---:|---|
| Scenario State | 30日 | 自動削除 |
| API Transcript | 90日 | マスク後削除 |
| Browser Screenshot | 30日 | 自動削除 |
| Contract Result | 1年 | Profile単位 |
| Golden Fixture | Git履歴 | Repository Policy |
| Evidence Package | Use Case Policy | 承認付き削除 |
| Secret／Token | 永続保存禁止 | Lease失効 |
| Microcks Catalog | 現行＋2 Major | Export後削除 |


<!-- END 06_共通データ・イベント設計.md -->


---

<!-- BEGIN 07_Twin別設計.md -->

---
title: Nexus Admin Twin Lab Twin別設計
version: 0.2
date: 2026-08-01
status: reviewed-design
---

# Nexus Admin Twin Lab Twin別設計

## 1. 実装パターン

各Twin Capabilityは、次の5パターンから選ぶ。製品ごとに一律採用しない。

| Mode | 用途 | 状態の正本 |
|---|---|---|
| Microcks Static | 読み取りExample、Schema確認 | Git Fixture |
| Microcks Stateful | 単一API内の軽量な状態遷移 | Microcks State |
| Custom Adapter | 複数API／製品をまたぐ状態 | Admin Twin Kernel |
| Browser-only | 公式APIがない機器UI | Kernel＋Browser Worker |
| Hybrid | Microcks契約＋Custom Behavior | Kernel |

## 2. Okta Twin

### 2.1 対象

- UC-01：グループ・メンバー取得
- UC-02：ユーザー非アクティブEvent Hook／System Log
- UC-03：認証イベント相関

### 2.2 実装方式

- OpenAPI契約、Example、Baseline Mock：Microcks
- Group／Identity状態：Admin Twin Kernel
- Okta互換レスポンス：Custom Adapter
- Event Hook：Microcks WebhookまたはKernel Dispatcher
- UI：Neutral UI＋Okta型Compatibility Mode

### 2.3 MVP API

```text
GET  /api/v1/users
GET  /api/v1/users/{id}
GET  /api/v1/groups
GET  /api/v1/groups/{id}
GET  /api/v1/groups/{id}/users
GET  /api/v1/logs
POST /api/v1/eventHooks
POST /api/v1/eventHooks/{id}/verify
```

Phase拡張：

```text
POST   /api/v1/groups/{groupId}/users/{userId}
DELETE /api/v1/groups/{groupId}/users/{userId}
POST   /scim/v2/Users
PATCH  /scim/v2/Users/{id}
```

### 2.4 MVP UI

- Directory > People
- Directory > Groups
- Group Details > People
- Applications > Assignment Summary
- Reports > System Log
- Event Hook Delivery Log
- Rate Limit Status

### 2.5 状態・失敗

- Active、Suspended、Deprovisioned
- Link Header Pagination
- 429＋Rate Limit Header
- Page間重複／欠落
- Group名変更
- Event Hook重複／欠落
- System Log反映遅延
- API成功後の応答消失

### 2.6 完了条件

- 1,000ユーザー、3 App Groupを複数Pageで取得
- API／UIのMember Count一致
- Contract Profile C4
- 公式Okta読み取り結果とのSchema比較合格

## 3. License Ledger Twin

### 3.1 目的

Excel／CSV台帳の値だけでなく、台帳の欠落、期限切れ、誤入力を再現する。

### 3.2 実装方式

Microcksは使用せず、Kernel Serviceとして実装する。XLSXを正本とせず、
取込時にHash、Version、Validation Resultを保存する。

### 3.3 必須列

```text
SystemId
OktaGroup
SKU
CountingRule
PurchasedQuantity
WarningThresholdPercent
CriticalThresholdPercent
ContractStart
ContractEnd
Owner
LastConfirmedAt
```

### 3.4 Validation

- 必須列、型、0以上
- Warningを有効化する場合はWarning > Critical
- 契約期間の重複・空白
- SystemId＋SKU一意性
- Okta Group存在
- LastConfirmedAtの鮮度
- Counting Ruleが許可値
- ファイルハッシュ

### 3.5 将来拡張

- Box／Zoom／Cato実プロビジョニング数との三点照合
- 月次True-up
- Procurement Ticket
- 複数契約・予約枠

## 4. Freshservice Twin

### 4.1 役割

Operations HubとしてAlert、Incident、Private Note、Evidence Link、Human Handoffを
再現する。

### 4.2 実装方式

- REST契約、Baseline Mock、Webhook：Microcks
- Ticket状態、Dedupe、Workflow副作用：Custom Adapter
- UI：Ticket List／Detail
- 公式Sandboxが利用可能な場合：Conformance Oracle

### 4.3 MVP API

```text
POST /api/v2/tickets
GET  /api/v2/tickets/{id}
PUT  /api/v2/tickets/{id}
POST /api/v2/tickets/{id}/notes
GET  /api/v2/tickets
```

### 4.4 Dedupe

`nexus_dedupe_key`を保持し、同一キーの未解決Ticketがあれば新規作成せず追記する。
公式Sandbox／本番のObject IDは環境間で同一と仮定せず、Logical Nameから
Environment Mappingを解決する。

### 4.5 失敗

- Ticket作成成功後の応答消失
- Noteのみ失敗
- Webhookループ
- 429
- Closed Ticketへの再発
- Custom Field未配置
- SandboxとProductionのID差異

## 5. Purview Audit Twin

### 5.1 役割

非同期監査検索、状態取得、Record Pagination、Exportを再現する。

### 5.2 実装方式

- Graph OpenAPI契約：Microcks
- Query Job／Record生成／Virtual Clock：Kernel Async Job Engine
- Callback／完了通知：Webhook Dispatcher

### 5.3 API

```text
POST /security/auditLog/queries
GET  /security/auditLog/queries/{id}
GET  /security/auditLog/queries/{id}/records
```

### 5.4 状態

```text
queued -> running -> succeeded
                  -> partially_succeeded
                  -> failed
                  -> expired
```

### 5.5 Evidence Package

```text
manifest.json
query-definition.json
audit.jsonl
audit.csv
retrieval-log.jsonl
errors.jsonl
sha256sums.txt
```

### 5.6 Failure

- 長時間Queued／Running
- Workload別遅延
- NextLink失効
- Record重複
- 期間境界漏れ
- 一部Page欠落
- 権限不足
- Query Expire

## 6. Cato Twin

### 6.1 役割

拠点、Socket、WAN、PoP、Metrics、Events、Auditを再現し、一次切り分けを検証する。

### 6.2 実装方式

- GraphQL Schema／Baseline Mock／Contract Test：Microcks
- Site時系列状態：初期はKernel
- Eclipse Ditto：Phase 4 Gateで比較PoC
- UI：Topology、Sites、Site Detail、Events、Metrics

### 6.3 Query

- accountSnapshot相当
- accountMetrics相当
- eventsFeed相当
- auditFeed相当

### 6.4 Phase 4制約

- 読み取りと分析のみ
- 設定変更、Socket再起動、Policy mutationは対象外
- APIデータの観測時刻と鮮度を必須表示

### 6.5 Ditto採用Gate

以下をすべて満たす場合だけ採用する。

- Network／Edge Twinの共通状態コードを30%以上削減
- 二重の状態正本を作らない
- 1,000 Twin、10状態更新/秒のPoCが安定
- 運用追加負荷が0.2 FTE以下
- Policy／Change Notificationが具体的価値を示す

満たさない場合はKernelを継続する。

## 7. Entra Sign-in／Risk Twin

### 7.1 実装方式

- Graph契約／Example：Microcks
- Sign-in履歴、Risk、Device Mapping：Kernel
- Investigation Report：Nexus Investigator

### 7.2 データ

- Result、IP、Location
- Device、Client App
- MFA Detail
- Conditional Access
- Risk Level／Detail
- Correlation ID
- Cato egress mapping

### 7.3 制約

アカウント停止、Password Reset、Session Revoke、端末隔離は自動実行しない。
事実、推論、信頼度、欠落Evidence、推奨を分離する。

## 8. Edge Device Twin

### 8.1 Adapter

```text
REST Adapter
SNMP Adapter
SSH Adapter
Browser Adapter
PDU Adapter
```

MVPは`health`と`reboot`に限定する。

### 8.2 実装方式

- 公式RESTがある場合：Microcks＋Custom Adapter
- Web UIのみ：Browser-only Twin
- 状態：Kernel
- BaSyx：AAS標準要件が確定した場合のみPoC

### 8.3 Safety

- Device／Operation Allowlist
- Cooldown
- Daily Limit
- Maintenance Window
- Pre-check／Post-check
- Maximum Retry 1
- Permit／Kill switch

### 8.4 BaSyx採用Gate

以下のいずれかが必要になった場合だけ評価する。

- 工場・設備ベンダーとのAAS交換
- AAS Registry／Submodel標準への適合
- 複数の産業機器を共通モデル化

単一Webカメラの再起動だけでは採用しない。

## 9. Box／Zoom／Cato User Twin拡張

UC-01 Phase 2では、次の三点照合を追加する。

1. Okta Groupの割当予定数
2. SaaS側の実プロビジョニング／課金対象数
3. 契約ライセンス数

差異は自動修正せず、種類を分類してFreshserviceへ起票する。

- Provisioning delay
- Orphan account
- Inactive but billable
- Group assignment missing
- Contract shortage

## 10. Twin追加の完了条件

- Contract Catalog
- Compatibility Profile
- Canonical Mapping
- Ownership Matrix
- Neutral UIまたは非UI理由
- Failure Catalog 5件以上
- Contract／E2E Test
- Security Review
- Runbook
- Known Gap


<!-- END 07_Twin別設計.md -->


---

<!-- BEGIN 08_シナリオ・Failure_Twin設計.md -->

---
title: Nexus Admin Twin Lab Scenario・Failure Twin設計
version: 0.2
date: 2026-08-01
status: reviewed-design
---

# Nexus Admin Twin Lab Scenario・Failure Twin設計

## 1. 目的

Scenario as Codeにより、初期状態、Contract Profile、時刻、イベント、障害、
期待結果を一つの再現可能な単位として管理する。MicrocksのMock例、Dispatcher、
Delay、Webhook／Callbackと、Admin Twin Kernelの共有状態・Fault Engineを
組み合わせる。

## 2. 責務分担

| 機能 | Microcks | Kernel／Toxiproxy |
|---|---|---|
| Schema／Example | 主担当 | 参照 |
| 固定HTTP応答 | 主担当 | - |
| 単一API状態 | 利用可 | 必要時 |
| Cross-provider状態 | - | 主担当 |
| Webhook／Callback | 契約・送信 | Delivery制御 |
| HTTP Delay | 利用 | Transport Fault |
| Timeout／Reset | - | Toxiproxy |
| Virtual Clock | - | 主担当 |
| Business Assertion | Test補助 | 主担当 |

## 3. Scenario定義

```yaml
apiVersion: nexus.lab/v1
kind: Scenario
metadata:
  name: license-cato-critical
  version: 1.1.0
  owner: license-operations
spec:
  compatibilityProfiles:
    - okta-2026-v1
    - freshservice-2026-v1
  clock:
    startAt: 2026-08-03T09:00:00+09:00
  dataset:
    identities: datasets/identity-1000.yaml
    groups: datasets/app-groups.yaml
    licenses: datasets/license-ledger-critical.xlsx
  microcks:
    imports:
      - contracts/okta/openapi.yaml
      - contracts/freshservice/openapi.yaml
    responseRules:
      - ref: microcks/okta-page2-rate-limit.yaml
  faults:
    - ref: faults/okta-page2-rate-limit.yaml
  triggers:
    - type: schedule
      at: 2026-08-03T09:05:00+09:00
      workflow: license-capacity-sentinel
  assertions:
    - path: result.cato.completeness
      operator: equals
      value: complete
    - path: result.cato.remainingPercent
      operator: lessThan
      value: 5
    - path: freshservice.openTicketCount
      operator: equals
      value: 1
    - path: mutations.production
      operator: equals
      value: 0
```

## 4. Lifecycle

```text
draft -> schema_validated -> peer_reviewed -> approved -> active -> archived
```

- Contract Test用FixtureはContract Reviewerが承認する。
- mutationを含むScenarioはSecurity Reviewerと対象サービスOwnerが承認する。
- Scenario Versionを変更せずFixtureを上書きしない。

## 5. Failure Pattern Catalog

### 5.1 認証・認可

- Token expired
- Invalid audience
- Missing scope
- Revoked credential
- Clock skew
- 401 after pagination
- Environment mismatch

### 5.2 API／GraphQL

- 400 malformed input
- 403 permission denied
- 404 target missing
- 409 concurrent update
- 429 with Retry-After
- 500 transient
- 503 maintenance
- GraphQL partial data＋errors
- Timeout／Connection reset
- Invalid JSON
- Schema drift

### 5.3 Pagination

- Duplicate item
- Missing item
- Empty intermediate page
- Cursor expired
- Infinite nextLink
- Page 2 failure
- Item changed during scan
- Total count inconsistency

### 5.4 Webhook／Callback

- Duplicate
- Delay
- Out-of-order
- Batched event
- Signature mismatch
- Endpoint 500
- Retry storm
- Dead letter
- Missing event
- Callback before polling observes completion

### 5.5 Async Job

- Long queued
- Stuck running
- Partial success
- Expired result
- Record count mismatch
- Late record
- Terminal state reversal

### 5.6 UI

- Session timeout
- Modal overlay
- Button renamed
- Column reordered
- Pagination changed
- Warning banner
- Slow loading
- Double click
- Confirmation text changed
- Read-only mode
- Unexpected external link

### 5.7 Data Quality

- Missing license row
- Duplicate SKU
- Negative quantity
- Stale confirmation date
- Group renamed
- Inactive member included
- Identity mapping missing
- Timezone mismatch
- Contract overlapping

## 6. 必須Scenario

| ID | Scenario | 期待結果 |
|---|---|---|
| S-001 | License Normal | Ticketなし、Evidenceのみ |
| S-002 | Optional Early Warning 8% | Feature有効時だけWarning通知 |
| S-003 | License Critical 4.4% | High Ticket 1件 |
| S-004 | License Shortage | Urgent、割当解除なし |
| S-005 | Okta Page 2 429 | Retry後に完全件数 |
| S-006 | Ledger Invalid | Fail Closed、Data Quality Ticket |
| S-007 | Ticket Response Lost | 状態照会で重複作成防止 |
| S-101 | Leaver Hook Duplicate | Query 1件、Delivery 3件 |
| S-102 | Purview Partial | Partial Manifest、要確認 |
| S-103 | Query Never Completes | Timeout、Human Handoff |
| S-201 | Cato Primary WAN Down | Secondary切替を根拠に分類 |
| S-202 | Cato API Stale | 原因断定禁止 |
| S-203 | GraphQL Partial Error | 不完全性を表示 |
| S-301 | Edge Restart Success | 再起動1回、Post-check成功 |
| S-302 | Restart Response Lost | 二重再起動なし |
| S-303 | Kill Switch | Side Effect 0件 |
| S-401 | Cato Egress False Positive | Low confidence、停止なし |
| S-402 | Missing Device Evidence | 断定せずHuman Review |

## 7. Resilience Mode

Browser Agent向けに、Seed付きで次を変化させる。

- 列順
- 非重要バナー
- メニュー折り畳み
- 読込遅延
- 文言の軽微変更
- モーダル位置
- セッション再認証
- ページサイズ
- UI Theme

Accessible Role／Nameを壊す変更と、見た目だけの変更を区別して試験する。

## 8. Reset／Snapshot

- Full Reset
- Scenario Snapshot Restore
- Provider-only Reset
- Virtual Clock Reset
- NATS Consumer Reset
- Microcks Import Reset
- Evidence保持付きReset

ResetはLab Administrator権限を必要とし、Run ID、操作者、対象、結果を監査する。

## 9. Assertion

- Canonical State
- Provider Response
- API Call Count
- Mutation Count
- Ticket／Note Count
- Webhook Delivery Count
- Evidence Hash
- Audit Order
- Microcks Contract Test Result
- No-production-route
- No-secret-in-log
- Human Handoff

## 10. Scenario Coverage

各Capabilityは以下を満たす。

- 正常系1件
- 境界値2件
- 認証失敗1件
- Rate Limit／Timeout 1件
- 重複／冪等性1件
- Data Quality 1件
- Evidence不完全1件
- Browser対象ならResilience 2件

## 11. Chaos制約

- Shared Labで無制限Chaosを実行しない。
- Namespace／Compose Projectを分離する。
- CPU／Memory枯渇は専用時間帯に行う。
- Evidence Store破壊試験はBackup後に行う。
- Production Nexus、Conformance ZoneへFaultを注入しない。


<!-- END 08_シナリオ・Failure_Twin設計.md -->


---

<!-- BEGIN 09_セキュリティ・ガバナンス設計.md -->

---
title: Nexus Admin Twin Lab セキュリティ・ガバナンス設計
version: 0.2
date: 2026-08-01
status: reviewed-design
---

# Nexus Admin Twin Lab セキュリティ・ガバナンス設計

## 1. セキュリティ目標

- LabからProductionへの誤接続を構造的に防ぐ。
- AIへ永続Credentialを渡さない。
- mutationをPermit、Target、期限、回数で拘束する。
- Microcks、Kernel、UIの変更をGitとAuditへ結び付ける。
- Contract Fixtureへ本番個人情報・Secretを持ち込まない。
- Twinの互換性限界を明示し、誤った安心感を防ぐ。

## 2. Threat Model

| Threat | 主な対策 |
|---|---|
| Lab ExecutorがProduction URLへ接続 | Egress deny、Target Registry、Audience分離 |
| Production SecretをLabへ登録 | OpenBao Path分離、Policy、Secret Scanner |
| Microcks UIで無承認Contract変更 | Git正本、UI変更の定期Export／Diff |
| Webhook偽装・Replay | HMAC、Timestamp、Event ID、Replay Window |
| Browser Prompt Injection | Domain固定、外部リンク遮断、Confirm再読取 |
| API Replayで二重mutation | Permit＋Valkey Idempotency＋状態照会 |
| Scenarioが権限を逸脱 | Schema Allowlist、Review、Namespace制限 |
| Evidence改ざん | SHA-256、Object Lock候補、Access Audit |
| MongoDB／Microcks侵害 | 内部限定、RBAC、Backup、Patch |
| Dependency／Container改ざん | Pin、SBOM、署名、Admission検証 |
| Compatibility Modeの知財問題 | Neutral既定、素材非複製、社内限定 |

## 3. Trust Boundary

```mermaid
flowchart LR
    H[Human] -->|SSO/MFA| N[Nexus]
    A[AI] -->|Schema Tool Call| G[Governance]
    N --> G
    G -->|Permit| E[Executor]
    E -->|Lab Credential| L[Lab Gateway]
    L --> M[Microcks]
    L --> K[Admin Twin Kernel]
    K --> D[(State/Event/Evidence)]
    C[Conformance Connector] -->|Read-only| P[Production SaaS]
    L -. blocked .-> P
```

## 4. Identity／RBAC

KeycloakをLab利用者とService IdentityのOIDC基盤として使用する。
Microcks、Portal、Scenario Consoleは共通Realmへ統合する。

| Role | 権限 |
|---|---|
| Lab Viewer | 状態、Contract、Evidence閲覧 |
| Scenario Operator | 承認済みScenario実行 |
| Scenario Author | Draft作成 |
| Contract Author | Contract／Example作成 |
| Contract Reviewer | Compatibility Profile承認 |
| Twin Developer | Adapter実装 |
| Security Reviewer | Permit／Network／Threat Review |
| Lab Administrator | 基盤・Backup管理 |
| Conformance Operator | 公式環境読み取り比較 |

Contract AuthorとReviewer、Scenario AuthorとApproverを分離する。

## 5. Permit

```json
{
  "permit_id": "prm-uuid",
  "environment": "lab",
  "provider": "edge-device",
  "operation": "reboot",
  "target_ids": ["camera-001"],
  "parameter_constraints": {},
  "max_attempts": 1,
  "not_before": "...",
  "expires_at": "...",
  "approval_ref": "apr-uuid",
  "scenario_run_id": "run-uuid"
}
```

PermitはEnvironment、Provider、Operation、Target、Parameter、回数、期間を拘束する。
Environmentが`lab`でないPermitをLab Executorは受理しない。

## 6. Credential

- OpenBaoで保管し、Executor起動時に短期Leaseする。
- LLM Context、Scenario YAML、Microcks ExampleへSecretを含めない。
- ProductionとLabのMount、Namespace、Policyを分離する。
- Browser Sessionごとに一時Credentialを発行する。
- Credential利用をAuditへ記録する。
- Microcks Admin Tokenは個人共有せずService Accountを使う。

## 7. Network

- Egress Default Deny
- Production SaaS Domain／IPを明示Block
- DNS PolicyでProduction Hostnameの利用を検知
- Admin UIは社内Network／VPN限定
- Conformance Zoneは別Subnet／別Credential
- Browser Workerは許可Domainだけ到達
- Microcks、MongoDB、PostgreSQL、NATS、Valkeyは外部非公開
- Shared Lab移行時はNetworkPolicyを必須にする

## 8. Webhook Security

- HMAC／Provider署名
- Timestamp／Replay Window
- Delivery IDとBusiness Event ID
- TLS
- Endpoint Allowlist
- Body Size Limit
- Schema Validation
- Invalid Payload Quarantine
- Retry上限とDead Letter

## 9. Browser Security

- 操作対象Domain固定
- Downloadは隔離Directoryへ限定
- Clipboard／File Uploadを既定拒否
- External Link遷移を禁止
- Confirmation画面でTargetとOperationを再確認
- Dangerous OperationはAPIを優先
- DOM Snapshot、Screenshot、Videoは機密区分を付与
- Session終了時にCookie／Storageを削除

## 10. Microcks固有統制

- Contract正本はGitであり、Microcks UI直接編集を正式変更としない。
- ImportはCIまたは署名済みJobから行う。
- Mock EndpointはLab Network内に限定する。
- Stateful MockのStateへSecret／個人情報を置かない。
- Contract Testの実API CredentialはConformance Zoneにだけ置く。
- MongoDBはMicrocks内部Catalog専用で、Canonical Dataを保存しない。
- Async Minion／Kafkaを追加する際はThreat Modelを再承認する。

## 11. Audit-before-side-effect

1. Intent生成
2. Input Schema検証
3. Policy評価
4. Approval確認
5. Permit発行
6. Audit Intent永続化
7. Credential Lease
8. Side Effect
9. Result／State照会
10. Evidence確定

Intentを永続化できない場合、mutationを実行しない。

## 12. Data Protection

- 実氏名、UPN、社員番号を既定で使用しない。
- Contract Test値はMask／Hashする。
- `.test`ドメインを使用する。
- ScreenshotのPersonal Dataを自動マスクする。
- Evidenceは暗号化しAccess Logを保持する。
- ExportにはLab Watermarkを付与する。
- 目的外の本番データCopyを禁止する。

## 13. UI／知財

- ベンダーロゴ、独自アイコン、画像、CSS、JavaScriptをコピーしない。
- Neutral UIを既定とする。
- Compatibility Modeは社内試験だけに使用する。
- 公式製品・公式Sandboxと誤認させないBannerを表示する。
- 非公開APIの解析を行わない。

## 14. Kill Switch

- Global
- Provider
- Operation
- Target
- Scenario
- Browser Worker

Governance API、Executor、Adapterの三点で確認し、いずれかが停止状態なら実行しない。

## 15. Security Gate

- Production route negative test
- Secret leakage scan
- RBAC negative test
- Permit expiry／environment mismatch
- Webhook replay
- Browser domain escape
- Evidence tamper
- Backup encryption
- Container vulnerability
- SBOM／License review
- MongoDB SSPL社内法務確認


<!-- END 09_セキュリティ・ガバナンス設計.md -->


---

<!-- BEGIN 10_テスト・受入計画.md -->

---
title: Nexus Admin Twin Lab テスト・受入計画
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab テスト・受入計画

## 1. 目的

Twin自体の正しさ、公式契約との互換性、Nexus Executorの安全性、異常時の
再現性、Evidence完全性を検証する。MicrocksのMock／Conformance Testを
組み込み、独自AdapterだけでContract Testを作り直さない。

## 2. Test Layers

```mermaid
flowchart TB
    U[Unit / Mapper / Validator]
    S[Schema / Lint]
    M[Microcks Mock Contract]
    I[Integration / State / Event]
    C[Conformance / Read-only Official]
    E[E2E Nexus Workflow]
    B[Browser / Resilience]
    F[Failure / Chaos]
    U --> S --> M --> I --> C --> E --> B --> F
```

## 3. テスト種別と責任

| 種別 | 主担当 | 実行頻度 |
|---|---|---|
| Unit | Developer | PRごと |
| Schema／Lint | CI | PRごと |
| Microcks Mock Test | CI／Microcks | PRごと |
| Integration | CI | PRごと |
| Conformance | Contract Reviewer | 月次／Release前 |
| E2E | QA／Product Owner | Sprintごと |
| Browser | QA | Sprint／UI Drift時 |
| Security | Security Reviewer | Gate前 |
| Backup／Restore | SRE | 四半期 |
| Chaos | SRE／QA | Gate前／専用時間 |

## 4. Contract Test

### 4.1 Git→Microcks

- OpenAPI／GraphQL／AsyncAPIのLint
- ExampleのSchema Validation
- Microcks Import
- Mock EndpointへのTest
- Custom AdapterへのMicrocks Test

### 4.2 Official Conformance

- 読み取り専用
- 最小件数
- 値を保存せずSchema／Header／Behaviorを比較
- 公式Sandboxを優先
- 本番しかない場合はChangeなしのQueryだけ
- Breaking DriftはRelease Block

## 5. UC-01受入

### 正常系

- App_Cato、App_Box、App_Zoomを取得
- Active Memberのみ集計
- 1,000 Identity、複数Pageを処理
- XLSX／CSV台帳をValidation
- Snapshotを履歴化
- EvidenceにContract Profileを記録

### 閾値

| 残率 | 必須判定 | Optional Early Warning有効時 |
|---:|---|---|
| 10.1% | Normal | Normal |
| 10.0% | Normal | Warning |
| 5.0% | Normal | Warning |
| 4.999% | Critical | Critical |
| 0% | Critical | Critical |
| -0.1% | Shortage | Shortage |

### 異常系

- 台帳欠落でFail Closed
- Group不存在でData Quality
- Page 2の429後にRetry-After準拠
- 不完全件数から残率を算出しない
- Ticket Response Lostでも重複作成しない
- 同一Critical状態は既存Ticketへ追記
- 解消時は自動CloseせずResolve候補を提示

### Exit

- Contract Profile：Okta C4、Freshservice C3以上
- E2E必須Scenario 7件合格
- Production route 0件
- S0／S1 Defect 0件

## 6. UC-02受入

- Event Hook重複排除
- 180日相当のVirtual期間
- 10万Record相当のPage処理
- 非同期Query状態
- JSONL／CSV／Manifest／SHA-256
- Partialを成功扱いにしない
- Query条件を再現可能
- Evidence改ざん検知
- Timeout時Human Handoff

## 7. UC-04受入

- Primary／Secondary回線判定
- Snapshot、Metrics、Events、Auditの相関
- Data Freshness表示
- GraphQL Partial Error処理
- 根拠と推論の分離
- Cato mutation 0件
- 10障害Scenario
- Ditto PoCは比較評価として別判定

## 8. UC-05受入

- Device／Operation Allowlist
- Permit
- Pre-check
- Reboot Side Effect 1回
- Post-check
- Cooldown／Daily Limit
- Kill switch
- Response Lost時の状態照会
- UI変更時の安全停止

## 9. UC-03受入

- Facts／Inference／Recommendation分離
- ConfidenceとMissing Evidence
- Cato egress false positive Scenario
- Managed／Unmanaged Device
- 自動Identity mutation 0件
- Freshservice Incident
- 全判断からEvidenceへ遡れる

## 10. Non-functional

| 項目 | MVP基準 |
|---|---|
| Reproducibility | 同一Seedで同一Business Result |
| Reset | 5分以内 |
| API p95 | 500ms未満、Fault除外 |
| Traceability | Run IDでAPI/Event/Decisionを追跡 |
| Security | Critical脆弱性なし |
| Recovery | 日次Backupから4時間以内 |
| Maintainability | Profile追加でWorkflow Core変更不要 |
| Observability | ErrorにCorrelation ID |
| Documentation | Known GapとSource Dateを更新 |

## 11. Browser Test

- Accessible Role／Name優先
- Neutral ModeとCompatibility Mode
- Session Expiry
- Modal／Overlay
- Slow response
- Column change
- Screenshot Evidence
- Domain escape negative test
- Resilience Seed保存

## 12. Evidence Integrity Test

- Manifest内の全Object Hash一致
- API TranscriptのCorrelation ID連続性
- Browser ScreenshotのRun ID
- Contract Test Result添付
- Partial／Unknownの伝播
- Audit IntentがSide Effectより先

## 13. Defect Severity

| Severity | 定義 | Gate |
|---|---|---|
| S0 | Production誤接続、Secret漏えい | 即停止 |
| S1 | 誤mutation、Evidence破損、二重処理 | 通過不可 |
| S2 | 契約不一致、主要Scenario失敗 | 原則通過不可 |
| S3 | 限定機能・UI不具合 | Risk受容可 |
| S4 | 文言・軽微表示 | Backlog可 |

## 14. Gate Reviewer

| Gate | Reviewer |
|---|---|
| G0A Microcks | Architect、Security、Platform Engineer |
| G0B Contract | Product Owner、SME、Contract Reviewer |
| G1 Platform | Architect、Security、SRE |
| G2 UC-01 | Product Owner、Okta／Freshservice SME |
| G3 UC-02 | Purview SME、Security |
| G4 Cato | Cato SME、Network Ops |
| G5 Edge | Device Owner、Security |
| G6 Sign-in | Security Ops、Identity SME |
| G7 Handover | Operations Owner、Sponsor |


<!-- END 10_テスト・受入計画.md -->


---

<!-- BEGIN 11_初期バックログ_WBS.md -->

---
title: Nexus Admin Twin Lab 初期バックログ・WBS
version: 0.2
date: 2026-08-01
status: execution-ready
---

# Nexus Admin Twin Lab 初期バックログ・WBS

## 1. 見積尺度

| Size | 目安 |
|---|---:|
| XS | 0.5～1人日 |
| S | 2～3人日 |
| M | 4～7人日 |
| L | 8～12人日 |
| XL | 分割必須 |

## 2. Epic

| Epic | 名称 | 優先 | Phase |
|---|---|---|---|
| E-00 | Business／Contract Discovery | P0 | 0B |
| E-01 | Microcks PoC／Integration | P0 | 0A～1 |
| E-02 | Repository／CI／GitOps | P0 | 1 |
| E-03 | Canonical State／Event | P0 | 1 |
| E-04 | Scenario／Fault／Clock | P0 | 1 |
| E-05 | Audit／Evidence | P0 | 1 |
| E-10 | Okta Twin | P0 | 2 |
| E-11 | License Ledger Twin | P0 | 2 |
| E-12 | Freshservice Twin | P0 | 2 |
| E-13 | License Capacity Sentinel | P0 | 2 |
| E-20 | Purview Twin | P1 | 3 |
| E-21 | Leaver Evidence | P1 | 3 |
| E-30 | Cato Twin／Ditto Gate | P1 | 4 |
| E-31 | Cato Site Triage | P1 | 4 |
| E-40 | Edge Device／BaSyx Gate | P2 | 5 |
| E-41 | Device Recovery | P2 | 5 |
| E-50 | Entra Risk Twin | P2 | 6 |
| E-51 | Sign-in Investigator | P2 | 6 |
| E-90 | Operations／Supply Chain | P1 | 全Phase |

## 3. Phase 0A：Microcks PoC

| ID | Task | Size | Dependency | 完了条件 |
|---|---|---:|---|---|
| MC-001 | Microcks 1.14.x Local起動 | S | - | Uber／Compose比較記録 |
| MC-002 | Okta OpenAPI Import | M | MC-001 | Groups Mock応答 |
| MC-003 | Cato GraphQL Import | M | MC-001 | Query Mock応答 |
| MC-004 | Stateful Mock検証 | M | MC-002 | 軽量State限界を記録 |
| MC-005 | Webhook／Callback検証 | M | MC-001 | Retry含むDemo |
| MC-006 | Custom Adapter Contract Test | M | MC-002 | Test結果をCI保存 |
| MC-007 | Git自動Import | M | MC-001 | PR Pipelineで反映 |
| MC-008 | MongoDB Backup／Restore | M | MC-001 | 復旧実証 |
| MC-009 | Keycloak OIDC統合 | M | MC-001 | Role分離 |
| MC-010 | License／Security Review | S | MC-001 | G0A承認 |

## 4. Phase 0B：Contract Discovery

| ID | Task | Size | Dependency | 完了条件 |
|---|---|---:|---|---|
| D-001 | 5 UCのAs-Is／To-Be確定 | M | - | Owner承認 |
| D-002 | Okta Contract Catalog | L | D-001 | UC-01/02範囲 |
| D-003 | Freshservice Contract Catalog | M | D-001 | Ticket/Webhook |
| D-004 | Purview Contract Catalog | L | D-001 | Async/Records |
| D-005 | Cato Contract Catalog | L | D-001 | Query/Rate/Freshness |
| D-006 | Edge対象機器2種選定 | M | D-001 | 管理方式確認 |
| D-007 | UI Interaction Map | L | D-002～6 | Browser操作 |
| D-008 | Synthetic Data Policy | M | - | Security承認 |
| D-009 | Freshservice Sandbox可否 | S | - | 契約／利用条件確認 |
| D-010 | Box／Zoom API可否 | M | - | Phase 2 Scope判断 |
| D-011 | Compatibility Profile初版 | L | D-002～5 | Known Gap含む |
| D-012 | MVP Scope Freeze | S | 全体 | G0B承認 |

## 5. Phase 1：共通基盤

| ID | Task | Size | 依存 |
|---|---|---:|---|
| P-001 | Monorepo／CODEOWNERS | S | - |
| P-002 | Docker Compose | M | MC-001 |
| P-003 | PostgreSQL Migration | M | - |
| P-004 | NATS JetStream | M | - |
| P-005 | Valkey Idempotency | M | - |
| P-006 | Keycloak Realm／RBAC | M | MC-009 |
| P-007 | OpenBao Lease | M | P-006 |
| P-008 | API Gateway／Egress Guard | L | P-002 |
| P-009 | Correlation／Trace | M | P-008 |
| P-010 | OpenTelemetry／Dashboards | L | P-009 |
| P-011 | S3 Evidence Store | L | - |
| P-012 | Audit-before-side-effect | L | P-003, P-011 |
| P-013 | Target Registry Adapter | M | P-008 |
| P-014 | Scenario JSON Schema | M | - |
| P-015 | Scenario Loader | L | P-014 |
| P-016 | Virtual Clock | L | P-015 |
| P-017 | Snapshot／Reset | L | P-003, P-015 |
| P-018 | Webhook Dispatcher | L | P-004 |
| P-019 | Fault Rule Engine | L | P-015 |
| P-020 | Toxiproxy | M | P-002 |
| P-021 | Scenario Console | L | P-015 |
| P-022 | Evidence Viewer | M | P-011 |
| P-023 | Backup／Restore Automation | L | P-003, P-011 |
| P-024 | SBOM／Image Signing | M | P-001 |

## 6. Phase 2：UC-01 MVP

### Okta Twin

| ID | Task | Size | 依存 |
|---|---|---:|---|
| O-001 | OpenAPI／Examples | M | D-002 |
| O-002 | Microcks Import | S | O-001, MC-007 |
| O-003 | Identity／Group Mapping | M | P-003 |
| O-004 | Users／Groups Adapter | L | O-003 |
| O-005 | Link Header Pagination | M | O-004 |
| O-006 | Error／Rate Limit | M | O-004 |
| O-007 | Group List／Detail UI | L | O-003 |
| O-008 | Contract／Conformance Test | L | O-002, O-004 |

### License Ledger

| ID | Task | Size | 依存 |
|---|---|---:|---|
| L-001 | XLSX／CSV Parser | M | D-001 |
| L-002 | Schema Validation | M | L-001 |
| L-003 | Version／Hash／History | M | P-003 |
| L-004 | Ledger UI | M | L-003 |
| L-005 | Boundary Fixtures | M | L-002 |

### Freshservice Twin

| ID | Task | Size | 依存 |
|---|---|---:|---|
| F-001 | OpenAPI／Examples | M | D-003 |
| F-002 | Microcks Import／Mock | S | F-001 |
| F-003 | Ticket／Note Adapter | L | P-003 |
| F-004 | Dedupe／Environment Mapping | M | F-003 |
| F-005 | Ticket UI | L | F-003 |
| F-006 | Webhook／Failure | M | P-018 |
| F-007 | Official Sandbox Conformance | M | D-009 |

### Workflow

| ID | Task | Size | 依存 |
|---|---|---:|---|
| W-001 | Weekly Schedule | S | P-013 |
| W-002 | Group Count／Completeness | M | O-004 |
| W-003 | Reconciliation／Severity | M | L-002, W-002 |
| W-004 | Ticket作成／追記 | M | F-003, F-004 |
| W-005 | Evidence Manifest | M | P-012 |
| W-006 | Retry／Backoff | M | O-006 |
| W-007 | 7必須Scenario | L | P-015～20 |
| W-008 | Browser Fallback | L | O-007, F-005 |
| W-009 | UAT／Runbook | M | 全体 |

## 7. Critical Path

```text
MC-001
→ MC-007
→ P-002/P-008
→ O-001/O-002/O-004
→ W-002/W-003
→ F-003/F-004
→ W-004/W-005/W-007
→ G2
```

Phase 0のSME Contract確定とMicrocks PoCの遅れがMVPへ直結する。

## 8. 最初の6 Sprint

| Sprint | 主成果 |
|---|---|
| 0 | Microcks PoC、採否Gate |
| 1 | Contract Discovery、Repository、Compose |
| 2 | State／Event／Scenario Foundation |
| 3 | Okta Mock＋Adapter＋UI |
| 4 | Ledger＋Reconciliation |
| 5 | Freshservice＋Dedupe＋Evidence |
| 6 | Failure、Browser、UAT、G2 |

## 9. Definition of Ready

- Business Outcomeが明確
- Contract IDが付与
- OwnerとReviewerが指定
- Synthetic Fixtureがある
- Security Classificationがある
- Dependencyが解消または明示

## 10. Definition of Done

- Code、Contract、Scenario、Test、Docを同一PRで更新
- Microcks Test合格
- Evidence生成
- Failure Scenario追加
- Critical／High脆弱性なし
- Known Gap更新
- Runbook更新


<!-- END 11_初期バックログ_WBS.md -->


---

<!-- BEGIN 12_ADR一覧.md -->

---
title: Nexus Admin Twin Lab ADR一覧
version: 0.2
date: 2026-08-01
status: decision-register
---

# Nexus Admin Twin Lab ADR一覧

## ADR-001：ユースケース駆動Twin

**Status:** Accepted

**Context:** 製品全体の再実装は保守不能になる。

**Decision:** Nexusが参照・操作するContract、状態、UI、Failureだけを実装する。

**Consequence:** Known Gapを機能単位で公開し、未実装機能を暗黙に保証しない。

**Revisit:** 新規Use Caseで既存モデルの70%以上を再利用できない場合。

---

## ADR-002：MicrocksをContract & Simulation Planeに採用

**Status:** Proposed for G0A Acceptance

**Context:** OpenAPI、GraphQL、Webhook、Contract Testを自作すると重複投資になる。

**Decision:** Microcks 1.14.xをPoC基準版とし、Contract Import、Baseline Mock、
Webhook／Callback、Conformance Testを担当させる。

**Consequence:** MongoDB、Microcks運用、Contract Git同期が追加される。

**Revisit:** PoCでGit自動化、GraphQL、Stateful、Callbackの必須条件を満たさない場合。

---

## ADR-003：MicrocksをCanonical Stateにしない

**Status:** Accepted

**Context:** Stateful Mockの軽量Storeは複数製品の業務整合性や長期履歴に不向き。

**Decision:** PostgreSQLをCanonical Stateとし、Microcks Stateは単一APIに閉じる。

**Consequence:** Custom Adapterは残るが、責務が明確になる。

---

## ADR-004：Functional Fidelity優先

**Status:** Accepted

**Decision:** Schema、状態遷移、ページング、エラー、非同期、監査を視覚的一致より優先する。

---

## ADR-005：Neutral UIを既定

**Status:** Accepted

**Decision:** 独自ブランドUIを標準とし、Compatibility Modeは社内Browser試験だけに使う。

---

## ADR-006：GitをContract正本とする

**Status:** Accepted

**Decision:** Microcks UIの直接変更を正本にせず、OpenAPI／GraphQL／AsyncAPIをGit管理する。

---

## ADR-007：Production Isolation

**Status:** Accepted

**Decision:** LabからProductionへのRouteを禁止し、Conformance Zoneを分離する。

---

## ADR-008：Valkeyを採用

**Status:** Accepted

**Context:** Idempotency／Lock用途で、ライセンスと運用の単純性を重視する。

**Decision:** Valkeyを短期Stateに使用し、業務履歴はPostgreSQLへ置く。

**Revisit:** Enterprise Support要件が発生した場合。

---

## ADR-009：NATS JetStreamをEvent Busに採用

**Status:** Proposed

**Decision:** Durable Event、Retry、ReplayをNATSで扱う。Microcks Async Minion／KafkaはMVPで導入しない。

**Revisit:** AsyncAPI Broker互換試験を本格化する場合。

---

## ADR-010：Microcks Shared LabはRegular Distribution

**Status:** Proposed

**Decision:** Local／CIはUberまたはTestcontainers、Shared Labは永続MongoDBを持つRegular構成とする。

**Consequence:** MongoDB SSPLの社内法務レビューが必要。

---

## ADR-011：Docker Composeから開始

**Status:** Accepted

**Decision:** MVPはComposeで再現し、同時利用、分離、可用性が閾値を超えたらk3sへ移行する。

**移行閾値:** 同時5チーム、月20回以上の共有Scenario、個別Namespace要求、95%超SLO。

---

## ADR-012：Eclipse Dittoは条件付き

**Status:** Accepted as Evaluation Gate

**Decision:** Cato／Edge Phaseで比較PoCを行い、コード削減、性能、運用負荷のGateを通過した場合だけ採用する。

---

## ADR-013：Eclipse BaSyxはAAS要件時のみ

**Status:** Accepted

**Decision:** AAS Registry／Submodel互換が必要な産業機器に限定して評価する。

---

## ADR-014：Freshservice公式SandboxをOracleとして併用

**Status:** Proposed

**Decision:** 契約上利用可能なら、Admin Setting／Ticket Contractの比較に使う。Failure InjectionとCross-SaaSはLabで行う。

---

## ADR-015：Scenario as Code

**Status:** Accepted

**Decision:** Dataset、Clock、Contract Profile、Fault、AssertionをGit管理する。

---

## ADR-016：Failure TwinをMVP必須

**Status:** Accepted

**Decision:** 429、Page失敗、台帳不正、Response Lost、DedupeをG2必須とする。

---

## ADR-017：S3互換Evidence Store

**Status:** Proposed

**Decision:** SeaweedFSを第一候補とし、ApplicationはS3 APIだけに依存する。

---

## ADR-018：AIとExecutorを分離

**Status:** Accepted by Nexus Principle

**Decision:** AIは調査・提案、Permitを持つExecutorだけがSide Effectを実行する。

---

## ADR-019：Official Contract DriftでRelease Block

**Status:** Accepted

**Decision:** Breaking Drift未解決のProfileに依存するExecutorを本番Releaseしない。

---

## ADR-020：本番データ非依存

**Status:** Accepted

**Decision:** Synthetic Dataを既定とし、Conformance結果の値は保存せずMask／Hashする。


<!-- END 12_ADR一覧.md -->


---

<!-- BEGIN 13_公式仕様・出典台帳.md -->

---
title: Nexus Admin Twin Lab 公式仕様・出典台帳
version: 0.2
date: 2026-08-01
status: verified-source-register
---

# Nexus Admin Twin Lab 公式仕様・出典台帳

## 1. 運用ルール

- 参照日は2026年8月1日。
- 製品・OSSの版は実装開始時に再確認する。
- Contract Profileへ参照URL、取得日、Schema Hashを記録する。
- Blogや二次情報ではなく、公式Documentation、Repository、API Referenceを優先する。

## 2. Microcks

### 確認事項

- Stable 1.14.0系をPoC基準とする。
- OpenAPI、AsyncAPI、GraphQL、gRPC等のMock／Contract Testを提供する。
- Stateful MockはSCRIPT Dispatcherと簡易Key/Value Stateを利用できる。
- 1.14系でOpenAPI Webhook／Callbackを扱える。
- Sharedな通常構成ではMongoDBを使用し、非同期機能を有効にする場合は
  Async MinionとKafka等が追加される。
- Kubernetes OperatorはGitOps／Sandbox-as-a-Serviceの拡張候補である。

### 公式URL

- https://github.com/microcks/microcks
- https://microcks.io/documentation/
- https://microcks.io/documentation/guides/usage/stateful-mocks/
- https://microcks.io/documentation/guides/usage/openapi-webhooks/
- https://microcks.io/documentation/guides/usage/openapi-callbacks/
- https://microcks.io/documentation/explanations/deployment-options/
- https://microcks.io/documentation/guides/installation/kubernetes-operator/

## 3. Eclipse Ditto

### 確認事項

- JSON Thing／Feature、Policy、Change Notification、HTTP／WebSocket等を提供する。
- 2026年7月時点で3.9.4が公開されている。
- EPL-2.0。
- Local Docker Composeの公式最低目安は2 CPU、4GB RAM。

### 公式URL

- https://eclipse.dev/ditto/
- https://eclipse.dev/ditto/intro-digitaltwins.html
- https://eclipse.dev/ditto/protocol-bindings.html
- https://github.com/eclipse-ditto/ditto

## 4. Eclipse BaSyx

### 確認事項

- Asset Administration ShellのRegistry、Repository、Submodel等を提供する。
- Go ComponentsはMITで、OIDC／ABAC等を持つ。
- Java Server SDK 2.0系は2026年7月末時点でMilestone Releaseであるため、
  本計画では本番前提にしない。

### 公式URL

- https://eclipse-basyx.org/
- https://github.com/eclipse-basyx/basyx-go-components
- https://github.com/eclipse-basyx/basyx-java-server-sdk

## 5. Okta

### 確認事項

- Event Hooksは指定イベントをHTTPS RESTで通知する。
- System Log APIはほぼリアルタイムの読み取りインターフェースである。
- APIにはRate Limit Headerと429がある。
- SCIMによるDownstream Provisioningを行える。

### 公式URL

- https://developer.okta.com/docs/concepts/event-hooks/
- https://developer.okta.com/docs/reference/system-log-query/
- https://developer.okta.com/docs/reference/rl-global-mgmt/
- https://developer.okta.com/docs/concepts/scim/

## 6. Microsoft Purview／Graph

### 確認事項

- Microsoft Graph v1.0にAudit Query作成、状態取得、Record一覧取得がある。
- Queryは非同期Jobとして設計する。
- Audit保持期間はライセンス、Policy、Record Typeにより変わるため、当社条件を
  Phase 0で確認する。初期Use Caseは180日相当を要求する。
- Office 365 Management Activity APIは継続収集用途として別設計する。

### 公式URL

- https://learn.microsoft.com/graph/api/security-auditcoreroot-post-auditlogqueries
- https://learn.microsoft.com/graph/api/security-auditlogquery-get
- https://learn.microsoft.com/graph/api/security-auditlogquery-list-records
- https://learn.microsoft.com/purview/audit-log-retention-policies
- https://learn.microsoft.com/office/office-365-management-api/office-365-management-activity-api-reference

## 7. Cato

### 確認事項

- GraphQL APIでQueryとMutationを提供する。
- accountSnapshot、accountMetrics、eventsFeed、auditFeedを対象候補とする。
- Query単位のRate Limit、データ反映遅延、API変更履歴をProfile化する。
- 2026年にもMutation追加等の更新が続いているため、月次Drift監視を行う。
- Technology Partner向け公式資料には、Integration Scoping承認後のAPI Key／Sandbox提供記載がある。
  当社の顧客利用に適用可能かCatoへ確認する。

### 公式URL

- https://support.catonetworks.com/hc/en-us/articles/34700657492253-Cato-API-Reference-for-Technology-Partners
- https://support.catonetworks.com/hc/en-us/articles/360014831317-Cato-API-AccountSnapshot
- https://support.catonetworks.com/hc/en-us/articles/360014905918-Cato-API-AccountMetrics
- https://support.catonetworks.com/hc/en-us/articles/360019839477-Cato-API-EventsFeed-Large-Scale-Event-Monitoring
- https://support.catonetworks.com/hc/en-us/articles/360017900857-Cato-API-AuditFeed
- https://support.catonetworks.com/hc/en-us/articles/5119033786653-Understanding-Cato-API-Rate-Limiting
- https://support.catonetworks.com/hc/en-us/articles/24102015484061-Cato-API-Potentially-Breaking-Changes-and-EoL

## 8. Freshservice

### 確認事項

- REST API、Workflow Automator、Webhook／Web Requestを提供する。
- 公式SandboxはEnterprise向け機能で、利用可能な場合はConformanceに活用する。
- SandboxへAdmin Setting等をCopyできる一方、Ticket等の業務データは同じように
  Copyされないため、Failure Scenarioの代替にはならない。
- SandboxとProductionでObject IDが異なり得るため、Hardcodeしない。

### 公式URL

- https://api.freshservice.com/
- https://support.freshservice.com/support/solutions/articles/50000009706-sandbox-in-freshservice
- https://support.freshservice.com/support/solutions/articles/50000010010-using-webhooks-with-the-workflow-automator
- https://support.freshservice.com/support/solutions/articles/50000010011-web-request-node

## 9. Supporting OSS License

| Component | License／状態 | 公式URL |
|---|---|---|
| Microcks | Apache-2.0 | https://github.com/microcks/microcks |
| Eclipse Ditto | EPL-2.0 | https://github.com/eclipse-ditto/ditto |
| Eclipse BaSyx Go | MIT | https://github.com/eclipse-basyx/basyx-go-components |
| Valkey | BSD-3-Clause | https://github.com/valkey-io/valkey |
| NATS Server | Apache-2.0 | https://github.com/nats-io/nats-server |
| SeaweedFS | Apache-2.0 | https://github.com/seaweedfs/seaweedfs |
| OpenBao | MPL-2.0 | https://github.com/openbao/openbao |
| OPA | Apache-2.0 | https://github.com/open-policy-agent/opa |
| Traefik | MIT | https://github.com/traefik/traefik |
| Keycloak | Apache-2.0 | https://github.com/keycloak/keycloak |
| MongoDB Community | SSPL-1.0 | https://www.mongodb.com/legal/licensing/community-edition |

## 10. 未解決の公式確認

| ID | 確認事項 | Owner | Gate |
|---|---|---|---|
| SRC-01 | 当社Okta OAuth Scope／Event Hook対象 | Okta SME | G0B |
| SRC-02 | Purview API権限と180日保持条件 | M365 SME | G0B |
| SRC-03 | Cato API Key Scope／Rate Limit | Cato SME | G0B |
| SRC-04 | Freshservice Enterprise Sandbox契約 | ITSM Owner | G0B |
| SRC-05 | Box／Zoom課金対象User API | SaaS Owner | Phase 2 |
| SRC-06 | 対象CameraのAPI／SNMP／ONVIF | Device Owner | G5 |
| SRC-07 | MongoDB SSPLの社内利用許可 | Legal／Procurement | G0A |
| SRC-08 | Cato公式API Sandboxの当社利用可否 | Cato SME／Vendor | G0B |


<!-- END 13_公式仕様・出典台帳.md -->


---

<!-- BEGIN 14_リポジトリ・フォルダ設計.md -->

---
title: Nexus Admin Twin Lab リポジトリ・フォルダ設計
version: 0.2
date: 2026-08-01
status: reviewed-design
---

# Nexus Admin Twin Lab リポジトリ・フォルダ設計

## 1. 構成

```text
workspace/src/nexus-2026/admin-twin-lab/
├── README.md
├── apps/
│   ├── admin-portal/
│   ├── scenario-console/
│   ├── webhook-inspector/
│   └── evidence-viewer/
├── services/
│   ├── api-gateway/
│   ├── admin-twin-kernel/
│   ├── scenario-controller/
│   ├── webhook-dispatcher/
│   ├── fault-injection/
│   ├── evidence-service/
│   └── virtual-clock/
├── adapters/
│   ├── okta/
│   ├── freshservice/
│   ├── purview/
│   ├── cato/
│   ├── entra-risk/
│   └── edge-device/
├── twins/
│   ├── license-ledger/
│   ├── ui-modules/
│   └── provider-profiles/
├── contracts/
│   ├── okta/
│   │   ├── openapi.yaml
│   │   ├── examples/
│   │   └── profile.yaml
│   ├── freshservice/
│   ├── purview/
│   ├── cato/
│   │   └── schema.graphql
│   ├── asyncapi/
│   ├── catalog/
│   └── source-register/
├── microcks/
│   ├── import-jobs/
│   ├── artifacts/
│   ├── dispatchers/
│   ├── test-definitions/
│   └── compose/
├── canonical/
│   ├── models/
│   ├── mappings/
│   ├── events/
│   └── errors/
├── scenarios/
│   ├── license/
│   ├── leaver-evidence/
│   ├── cato-site/
│   ├── edge-device/
│   ├── suspicious-signin/
│   ├── faults/
│   └── datasets/
├── workflows/
│   ├── license-capacity-sentinel/
│   ├── leaver-evidence-preservation/
│   ├── cato-site-triage/
│   ├── edge-device-recovery/
│   └── suspicious-signin-investigator/
├── tests/
│   ├── unit/
│   ├── schema/
│   ├── microcks/
│   ├── contract/
│   ├── conformance/
│   ├── integration/
│   ├── e2e/
│   ├── browser/
│   ├── security/
│   └── chaos/
├── deploy/
│   ├── compose/
│   ├── k3s/
│   ├── keycloak/
│   ├── openbao/
│   ├── observability/
│   ├── backup/
│   └── network-policy/
├── docs/
│   ├── architecture/
│   ├── adr/
│   ├── runbooks/
│   ├── threat-model/
│   ├── compatibility/
│   └── operations/
├── scripts/
│   ├── seed/
│   ├── reset/
│   ├── microcks-import/
│   ├── contract-diff/
│   ├── conformance/
│   └── backup/
├── supply-chain/
│   ├── sbom/
│   ├── licenses/
│   ├── image-lock.json
│   └── exceptions.yaml
└── .github/
    ├── CODEOWNERS
    └── workflows/
```

## 2. Contract管理

- ProviderごとにSchema、Example、Profile、Sourceを近接配置する。
- Microcks Import用ArtifactをGitにCommitする。
- Microcks UI上の変更をNightly Exportし、Gitとの差分を検出する。
- Contract Major VersionをURL／Profileで識別する。
- Official Sampleを保存する場合は値を匿名化し、Source Metadataを付ける。

## 3. Branch／PR

- Trunk-based Development
- 短命Feature Branch
- CODEOWNERSでContract、Security、Scenarioを分離Review
- ADRが必要な変更はPR Templateで検出
- Breaking ContractはMajor VersionとMigration Noteを必須化

## 4. Naming

- Provider：lower-kebab-case
- Contract ID：`OKTA-GROUP-LIST-USERS-001`
- Scenario：期待する業務結果が分かる名称
- Fixture：実会社名、実メール、実IDを含めない
- Image：Digest固定
- Version：Semantic Versioning

## 5. CI Pipeline

```text
markdown-lint
-> contract-lint
-> unit
-> schema
-> build
-> sbom
-> license-policy
-> image-sign
-> microcks-import-test
-> microcks-mock-test
-> integration
-> compose-e2e
-> browser
-> evidence-integrity
-> security-scan
-> package
```

Conformance Testは通常PRから分離し、承認付きWorkflowで実行する。

## 6. Release Artifact

- Container Images＋Digest
- SBOM
- License Report
- Contract Bundle
- Compatibility Profiles
- Scenario Bundle
- DB Migration
- Runbook
- Known Gap
- Validation Report

## 7. Repository Quality Gate

- 空Markdown禁止
- 800文字未満の設計文書はReview対象
- 未完了・保留を示す仮マーカーをRelease Artifactに残さない
- Frontmatter Version一致
- Broken relative link禁止
- Code Fence不整合禁止
- Document ManifestにSHA-256登録


<!-- END 14_リポジトリ・フォルダ設計.md -->


---

<!-- BEGIN 15_OSS採用評価・統合設計.md -->

---
title: Nexus Admin Twin Lab OSS採用評価・統合設計
version: 0.2
date: 2026-08-01
status: reviewed-recommendation
---

# Nexus Admin Twin Lab OSS採用評価・統合設計

## 1. 結論

Admin Twin Labは、単一の「デジタルツインOSS」で全要件を満たす構成にはしない。
次の責務分担を採用する。

- **Microcks：採用推奨** — Contract、Baseline Mock、Webhook／Callback、Contract Test
- **Admin Twin Kernel：自作継続** — Cross-SaaS状態、Scenario、Fault、Async Job、Evidence
- **Eclipse Ditto：条件付きPoC** — Cato／Edgeの高頻度状態管理に価値がある場合
- **Eclipse BaSyx：条件付きPoC** — AAS標準・産業機器連携が必要な場合
- **WireMock：テスト補助** — 個別AdapterのUnit／Integration Fault
- **FIWARE／DTaaS／OpenTwins：中核非採用** — 現在のUse Caseに対して過剰または焦点不一致

## 2. 評価基準

| Criterion | Weight | 説明 |
|---|---:|---|
| API／Contract適合 | 25 | REST、GraphQL、Webhook、Schema、Test |
| State／Behavior | 15 | 状態遷移、複数Entity、履歴 |
| Event適合 | 10 | Webhook、Callback、Pub/Sub |
| 成熟度／運用性 | 15 | Release、Docs、Deploy、Backup |
| License／調達 | 10 | 社内Policyとの適合 |
| 統合コスト | 15 | 既存Nexus／Kernelとの接続 |
| Use Case適合 | 10 | UC-01～05への直接価値 |

## 3. 比較結果

5点満点のArchitecture Fit評価であり、製品の一般的な優劣ではない。

| Candidate | Contract | State | Event | Ops | License | Integration | UC Fit | Weighted |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Microcks | 5 | 2 | 5 | 4 | 4 | 5 | 5 | **4.30** |
| WireMock | 4 | 2 | 3 | 5 | 4 | 5 | 3 | 3.80 |
| Eclipse Ditto | 2 | 5 | 4 | 4 | 4 | 2 | 3 | 3.25 |
| FIWARE NGSI-LD | 2 | 5 | 5 | 4 | 2 | 2 | 2 | 3.05 |
| Eclipse BaSyx | 1 | 4 | 3 | 3 | 5 | 2 | 2 | 2.60 |
| DTaaS | 1 | 3 | 3 | 2 | 4 | 2 | 2 | 2.20 |
| OpenTwins | 1 | 4 | 3 | 2 | 4 | 1 | 1 | 2.10 |

## 4. Microcks採用範囲

### 4.1 担当させる

- OpenAPI／GraphQL／AsyncAPI ArtifactのCatalog
- Example-driven Baseline Mock
- REST／GraphQL Mock Endpoint
- Stateful Mockによる単一APIの軽量状態
- OpenAPI Webhook／Callback
- Mock Delay
- Custom AdapterのContract／Conformance Test
- GitからのArtifact Import
- API Version／Operation可視化

### 4.2 担当させない

- Identity、Group、Ticket等のCanonical State
- Cross-SaaS Workflow状態
- Purview長時間Jobの正本
- License Snapshot履歴
- Idempotency／Distributed Lock
- Nexus Permit／Approval
- Evidence Packageの正本
- Network／Deviceの長期Time-series
- Browser UI

### 4.3 Microcks Stateful Mockの利用条件

以下をすべて満たす操作だけに使う。

- 状態が単一Service／Operation内で完結
- 永続監査を必要としない
- Cross-provider整合性がない
- Scenario Resetで消えてよい
- 複雑なTransaction／Concurrencyを必要としない

条件を満たさない場合はCustom Adapterを使う。

## 5. Microcks配置

### Local／CI

- Microcks Uber DistributionまたはTestcontainers
- In-memory／短命環境
- PRごとにContract ImportとMock Test
- Test終了後に破棄

### Shared Lab

- Regular Distribution
- 永続MongoDB
- Keycloak OIDC
- Git自動Import
- Backup／Restore
- API Gateway配下
- Lab Network限定

### MVPで導入しないもの

- Async Minion
- Kafka Broker
- Kubernetes Operator

NATSを既存Event Busとして使用し、MicrocksはWebhook／Callbackの契約検証を担う。
AsyncAPI Broker互換試験が具体的要件になった時点でAsync Minionを再評価する。

## 6. G0A Microcks PoC

### PoC Scenario

1. Okta Group User APIをOpenAPIからMock
2. Link Header Paginationを再現
3. Page 2だけ429を返す
4. Cato GraphQL QueryをMock
5. Stateful Mockで二段階状態遷移
6. OpenAPI Callback／Webhookを受信Endpointへ送信
7. Custom AdapterをMicrocks Contract Testで検証
8. Git Commitから自動Import
9. MongoDB Backup／Restore
10. Keycloak Role分離

### 合格基準

| Criterion | Pass |
|---|---|
| OpenAPI Mock | Okta主要Operationを再現 |
| GraphQL | Cato QueryのSchema／Exampleを再現 |
| Stateful | 軽量Stateの限界を説明可能 |
| Webhook／Callback | Delivery LogとRetryを確認 |
| Contract Test | Adapterの意図的Breaking Changeを検出 |
| GitOps | Clean環境へ再現可能 |
| Recovery | 30分以内にCatalog復旧 |
| Security | Anonymous Admin不可、Role分離 |
| Resource | MVP Shared Lab想定16GB RAM以内 |
| Legal | MongoDB SSPL社内利用が承認または条件明示 |

1件でもSecurity／Legalの必須条件を満たさない場合、Microcks Shared Lab採用を
保留し、CIの短命利用だけに限定する。

## 7. MongoDB依存への対処

Microcks Shared構成のCatalog永続化にはMongoDBを使用する。MongoDB Communityは
SSPLであり、社内の「OSSのみ」Policyと一致しない可能性がある。

### 方針

- 「Apache-2.0のMicrocks」と「SSPLのMongoDB」を別々に審査する。
- Admin Twin Labは社内利用であり、MongoDBそのものを第三者へService提供しない。
- MongoDB Sourceを改変しない。
- 法務・調達の承認をG0A条件とする。
- 未検証のMongo互換DBへ置き換えない。

### Fallback

MongoDB利用が認められない場合：

1. MicrocksはUber／TestcontainersによるCI短命利用に限定
2. Contract正本はGitで維持
3. Shared Mock EndpointはCustom Adapterで提供
4. MicrocksのCatalog／UIは必須要件から外す
5. 商用MongoDB Licenseの費用対効果を別途評価

これによりMicrocks撤退時もContract ArtifactとKernelは失われない。

## 8. Eclipse Ditto評価

### 適用候補

- Cato Site／Socket／WANのObserved State
- Edge DeviceのDesired／Reported State
- Change Notification
- Entity単位Policy

### 非適用

- License台帳
- Ticket
- Purview Audit Record
- Contract Mock

### PoC比較

| 項目 | Kernel単独 | Kernel＋Ditto |
|---|---|---|
| Model実装量 | Baseline | 30%以上削減が必要 |
| Source of Truth | PostgreSQL | 二重正本禁止 |
| 1,000 Twin | 必須 | 必須 |
| 10 Update/sec | 必須 | 必須 |
| Query p95 | 1秒以内 | 1秒以内 |
| 24時間安定 | 必須 | 必須 |
| 追加運用 | Baseline | 0.2 FTE以下 |

Gate未達なら採用しない。

## 9. Eclipse BaSyx評価

AAS Registry、Submodel、産業資産の標準交換が必要になった場合だけPoCを行う。
Webカメラ等の少数機器に対する再起動だけなら、Adapter SDKの方が単純である。

Java 2.0系がMilestone段階である間は中核採用せず、Go Componentsを含めて
実運用成熟度を比較する。

## 10. 非採用候補

### FIWARE NGSI-LD

関係モデルとSubscriptionは強力だが、JSON-LD／Ontology、Context Broker、
API互換層の追加がMVPに対して過剰。将来Enterprise Operations Knowledge Graphを
構築する場合に再評価する。

### DTaaS

Reusable Twin Asset／Runnerの考え方はScenario Packageへ取り込むが、Okta等の
互換Contractを直接提供しないためCoreには採用しない。

### OpenTwins

3D／IoT／Simulation中心でAdmin SaaS Use Caseと距離があり、Coreに採用しない。

### WireMock

個別HTTP Faultには有効だが、共有Contract CatalogとGraphQL／Conformanceの中核は
Microcksへ一本化する。Adapterの局所Testでのみ使用可能とする。

## 11. 責務境界の禁止事項

- MicrocksとKernelの両方を同じEntityの正本にしない。
- ContractをMicrocks UIだけに保存しない。
- Ditto導入前にCanonical ModelをDitto形式へ固定しない。
- BaSyxを「デジタルツインだから」という理由だけで導入しない。
- OSS数を増やすこと自体を成果としない。

## 12. 採用後レビュー

| Timing | Review |
|---|---|
| G0A | Microcks技術・Security・Legal |
| G2 | UC-01でMicrocksが削減した実工数 |
| G4 | Ditto比較PoC |
| G5 | BaSyx必要性 |
| 半年ごと | Version、License、Community、CVE、Exit Cost |


<!-- END 15_OSS採用評価・統合設計.md -->


---

<!-- BEGIN 16_運用・SRE設計.md -->

---
title: Nexus Admin Twin Lab 運用・SRE設計
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab 運用・SRE設計

## 1. 運用方針

Admin Twin Labは本番業務システムではないが、Nexusの本番投入判定に利用する
品質基盤である。可用性を過剰設計せず、再現性、復旧性、契約鮮度、Evidence完全性を
優先する。

## 2. Service Catalog

| Service | Owner | Criticality | State |
|---|---|---|---|
| API Gateway | Platform Owner | High | Config |
| Microcks | Contract Platform Owner | High | MongoDB＋Git |
| Admin Twin Kernel | Nexus Engineering | High | PostgreSQL |
| Scenario Controller | Nexus Engineering | High | PostgreSQL＋Git |
| Webhook Dispatcher | Nexus Engineering | Medium | NATS |
| PostgreSQL | Platform Owner | High | Persistent |
| MongoDB for Microcks | Platform Owner | Medium | Persistent |
| NATS JetStream | Platform Owner | Medium | Persistent／Replayable |
| Valkey | Platform Owner | Medium | Ephemeral |
| Evidence Store | Security／Platform | High | Persistent |
| Keycloak | Identity Platform Owner | High | Persistent |
| OpenBao | Security Platform Owner | High | Persistent Secret |
| Browser Worker | Automation Owner | Medium | Disposable |
| Observability | SRE | Medium | Persistent Metrics/Logs |

## 3. SLO

| Indicator | MVP SLO |
|---|---:|
| Shared Lab availability | 平日業務時間95% |
| Scenario start success | 98% |
| Scenario reset | 5分以内 |
| Contract import success | 99% |
| Evidence hash completeness | 100% |
| Production route violation | 0件 |
| Secret leakage | 0件 |
| API p95 | 500ms未満、Fault除外 |
| Webhook dispatch | 60秒以内、Delay Scenario除外 |
| RPO | 24時間 |
| RTO | 4時間 |

SLO違反は本番業務障害ではなく、Nexus Release Gateへの影響として扱う。

## 4. Observability

### Metrics

- Microcks import／test success
- Contract Profile別Drift
- Adapter request count／latency／error
- HTTP 429／5xx
- Scenario queue／duration／failure
- Webhook retry／dead letter
- NATS consumer lag
- PostgreSQL／MongoDB capacity
- Evidence object／hash failure
- Browser session success
- Production route denied count
- Secret scan finding

### Logs

- JSON structured log
- Correlation ID、Run ID、Contract Profile
- Personal Data mask
- Secret pattern redact
- 90日保持
- Microcks、Gateway、Adapter、Kernelの時刻同期

### Traces

`Nexus -> Gateway -> Microcks/Adapter -> Kernel -> Event -> Freshservice Twin`を
単一Traceで追跡する。

## 5. Dashboard

1. Lab Health
2. Contract Drift
3. Scenario Quality
4. Evidence Integrity
5. Security Boundary
6. Capacity
7. Backup／Restore
8. OSS Version／CVE

## 6. Alert

| Severity | 条件 | 対応 |
|---|---|---|
| P1 | Production接続、Secret漏えい、誤mutation | Global Kill、即時調査 |
| P2 | Evidence破損、Contract Test全面失敗 | Release停止、当日対応 |
| P3 | 個別Twin停止、Backup失敗 | 2営業日以内 |
| P4 | Capacity Warning、軽微Drift | Backlog／定例対応 |

## 7. Backup

| Component | 方法 | 頻度 | Restore Test |
|---|---|---:|---:|
| Git Contracts／Scenarios | Remote Repository | Pushごと | 四半期Clone |
| PostgreSQL | `pg_dump`＋Volume Snapshot | 日次 | 月次 |
| MongoDB／Microcks | `mongodump`＋Artifact Export | 日次 | 月次 |
| Keycloak | DB Backup＋Realm Export | 日次／変更時 | 四半期 |
| Evidence Store | Secondary Volume／Object Copy | 日次 | 月次Sample |
| NATS JetStream | Stream Snapshot／Config Export | 日次 | 四半期 |
| Valkey | Backup対象外 | - | Rebuild Test |
| Grafana等 | Provisioning as Code | 変更時 | Clean Deploy |
| OpenBao | Storage Snapshot／Recovery Key Policy | 日次 | Security手順で四半期 |

## 8. Rebuild優先

Labは「Restoreだけ」ではなく、GitとBackupからClean Rebuildできることを重視する。

```text
Infrastructure Deploy
→ Keycloak/OpenBao Restore
→ PostgreSQL/MongoDB Restore
→ Microcks Contract Import
→ Scenario/Dataset Seed
→ Evidence Link検証
→ Smoke Test
```

四半期に1回、別Project Name／Namespaceへ再構築する。

## 9. Patch／Upgrade

| Category | Target |
|---|---:|
| Critical CVE、外部到達可能 | 7日以内 |
| High CVE | 30日以内 |
| Regular Minor | 月次Window |
| Major | 四半期評価＋Contract Regression |
| API Contract Update | 月次DriftまたはVendor通知後 |

### Upgrade手順

1. Release Note／License差分
2. SBOM差分
3. Backup
4. Integration環境Upgrade
5. Golden Scenario
6. Contract Drift
7. Browser Regression
8. Shared Lab切替
9. Rollback Window維持

Microcks、MongoDB、Keycloakは互換Matrixを作り、同時Upgradeを避ける。

## 10. Capacity

### MVP初期値

- Identity：1,000～10,000
- Group：100
- Contract Operation：100～300
- Scenario Run：月100
- Evidence：月50GB未満
- Concurrent Browser Worker：2

### Scale Trigger

- Disk 70%：Capacity Review
- Disk 85%：新規Scenario停止
- MongoDB／PostgreSQL p95 1秒超：Index／Resource Review
- Concurrent User 5チーム超：k3s Gate
- Evidence月100GB超：Retention／Archive Review

## 11. Incident Response

### Flow

```text
Detect
→ Classify
→ Kill／Isolate
→ Preserve Evidence
→ Restore Service
→ Validate Contracts
→ Resume Gate
→ Postmortem
```

P1／P2はBlameless Postmortemを必須とし、ScenarioまたはTestを再発防止策として追加する。

## 12. Change Window

- Shared Lab：平日18時以降または利用者合意時間
- Contract Import：自動、Breakingは承認制
- DB Major Upgrade：専用Window
- Scenario Dataset変更：Version付与
- Production Conformance Credential変更：Security Review

## 13. Runbook一覧

- RB-001 Lab Start／Stop
- RB-002 Full Reset
- RB-003 Microcks Contract Import Failure
- RB-004 MongoDB Restore
- RB-005 PostgreSQL Restore
- RB-006 Evidence Hash Failure
- RB-007 NATS Consumer Lag
- RB-008 Webhook Retry Storm
- RB-009 Production Route Attempt
- RB-010 Secret Exposure
- RB-011 Browser Worker Stuck
- RB-012 Contract Breaking Drift
- RB-013 Keycloak Access Recovery
- RB-014 OpenBao Recovery
- RB-015 k3s Migration

RunbookにはTrigger、Impact、Safety Check、Procedure、Validation、Escalationを必須化する。

## 14. Service Review

月次：

- SLO
- Contract Drift
- Scenario Coverage
- CVE／Version
- Backup Restore
- Capacity
- Known Gap
- OSS Community Health
- Cost／FTE

半年ごとにMicrocks、Ditto、BaSyx、MongoDB依存の継続妥当性を見直す。


<!-- END 16_運用・SRE設計.md -->


---

<!-- BEGIN 17_OSSライセンス・調達・供給網計画.md -->

---
title: Nexus Admin Twin Lab OSSライセンス・調達・供給網計画
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab OSSライセンス・調達・供給網計画

## 1. 目的

OSSまたはSource-available Componentの利用条件、Security更新、Artifact完全性、
Support／撤退方法を開発開始前に明確化する。「無償で取得できる」ことと
「当社のOSS Policyに適合する」ことを同一視しない。

## 2. License Policy

| Class | 例 | 方針 |
|---|---|---|
| Permissive | Apache-2.0、MIT、BSD | Notice／SBOMで原則許可 |
| Weak Copyleft | MPL-2.0、EPL-2.0 | 改変範囲・配布形態をReview |
| Strong／Network Copyleft | AGPL等 | Legal Review必須 |
| Source-available | SSPL等 | OSSとは区別しLegal／Procurement承認 |
| Commercial | Vendor License | 費用、Support、Exit条件を契約 |

Admin Twin Labは社内利用を前提とするが、将来グループ外提供、Managed Service化、
OSS公開を行う場合は再審査する。

## 3. Initial BOM

| Component | Planned Role | License | Risk／Action |
|---|---|---|---|
| Microcks | Contract／Mock／Test | Apache-2.0 | Notice、Version Pin |
| MongoDB Community | Microcks Catalog | SSPL-1.0 | **G0A Legal承認必須** |
| PostgreSQL | Canonical State | PostgreSQL License | Permissive |
| Keycloak | OIDC／RBAC | Apache-2.0 | Transitive License Scan |
| NATS Server | Event Bus | Apache-2.0 | Version Pin |
| Valkey | Idempotency／Lock | BSD-3-Clause | Permissive |
| SeaweedFS | S3 Evidence | Apache-2.0 | Data Durability Test |
| OpenBao | Secret | MPL-2.0 | 改変時Review |
| OPA | Policy | Apache-2.0 | Bundle署名 |
| Traefik | Gateway候補 | MIT | Plugin License確認 |
| Toxiproxy | Fault Injection | MIT | Test環境限定 |
| OpenTelemetry | Telemetry | Apache-2.0 | Collector Image Pin |
| Grafana Stack | Visualization／Logs | Pinned版のLicense確認 | AGPL等をPolicy Review |
| Eclipse Ditto | Optional Twin State | EPL-2.0 | G4採用時Review |
| Eclipse BaSyx | Optional AAS | MIT中心 | Module別確認 |
| Playwright | Browser | Apache-2.0 | Browser Binary管理 |

最終BOMはContainer Image内のTransitive PackageまでSBOMで確定する。

## 4. MongoDB SSPL Decision

### 事実整理

- Microcks本体はApache-2.0である。
- Shared／Persistent DeploymentではMongoDBを使用する。
- MongoDB CommunityはSSPL-1.0であり、OSI認定OSSとして扱わない。
- MongoDB公式FAQ上、MongoDBそのものを第三者へService提供する場合に特別な条件が問題となる。

### 当社方針

- 社内Lab利用、MongoDB非改変、第三者へのMongoDB Service提供なしを前提とする。
- Legal／Procurementが当社Policy上の利用可否を書面化する。
- 承認されない場合はShared Microcksを採用しない。
- 「互換DBに差し替え可能」と未検証の主張をしない。

## 5. Procurement／Support

### OSS Component

- Community Supportだけで許容できるかをCriticalityごとに判定する。
- Microcks／MongoDB／KeycloakのCommercial Support要否をG2後に見直す。
- Vendor Supportを購入する場合、Response Time、Security Patch、Version Support、
  Data Portabilityを契約へ含める。

### 予算項目

- Commercial MongoDB Option
- Microcks Support／Training
- CI Runner／Registry
- Vulnerability／License Scanner
- Backup Storage
- Security Review
- 外部OSS法務相談

## 6. Supply-chain Control

### Build

- Container ImageをDigest固定
- Dependency Lock File
- Reproducible Buildを目標
- CI Runnerを分離
- 外部Scriptの直接Pipe実行禁止

### Verify

- CycloneDXまたはSPDX SBOM
- Cosign等によるImage署名
- Provenance／Build Metadata
- Vulnerability Scan
- Malware／Secret Scan
- License Policy Scan

### Deploy

- 署名済みImageだけ許可
- Registry Allowlist
- Latest Tag禁止
- Helm／Compose Artifact Hash固定
- Emergency Exceptionは期限付き

## 7. CVE SLA

| Severity | SLA |
|---|---:|
| Critical、Reachable | 7日 |
| High、Reachable | 30日 |
| Medium | 次回Quarterly Review |
| Not Reachable | 根拠を記録しRisk受容 |

Exploitability、Network Exposure、Data Sensitivityを加味し、CVSSだけで判断しない。

## 8. Version Policy

- Production-like Shared LabはSupported Releaseを使用する。
- PoC Snapshot／Milestoneは隔離し、本線へ入れない。
- Microcksは1.14.xを初期Baselineとし、最新Stable確認後にPinする。
- DittoはG4時点のStableを再選定する。
- BaSyx Java Milestoneは本番相当Gateへ使用しない。
- Major Versionを2世代以上遅らせない。

## 9. License Notice／Attribution

Release Artifactに以下を含める。

- `THIRD_PARTY_NOTICES`
- Component、Version、License、Source URL
- License Text
- Modified／Unmodified
- SBOM Hash
- Image Digest

## 10. Fork／Abandonment

Fork判断：

- Critical Security Fixが90日以上提供されない
- Breaking Changeへの対応が不可能
- Community停止
- License変更が当社Policyに不適合

Fork前に、代替、Commercial Support、Component撤退を比較する。独自Forkは
Maintenance Ownerと年間工数を明示しなければ承認しない。

## 11. Component Exit

| Component | Exit Method |
|---|---|
| Microcks | Git Contract＋Custom Adapterで継続 |
| MongoDB | Microcks Catalog Export後にShared Microcks停止 |
| Ditto | Canonical ModelへExportしKernelへ戻す |
| BaSyx | AAS JSON／Registry Export |
| Valkey | Ephemeral State再生成 |
| SeaweedFS | S3 APIで別Object StoreへCopy |
| NATS | Event Schema保持、別Broker Adapter |

## 12. Approval Gate

G0Aで承認するもの：

- Microcks／MongoDB License
- Initial BOM
- Image Source
- SBOM／署名方式
- CVE SLA
- Community-only SupportのRisk
- Component Exit Plan


<!-- END 17_OSSライセンス・調達・供給網計画.md -->


---

<!-- BEGIN 18_移行・展開・撤退計画.md -->

---
title: Nexus Admin Twin Lab 移行・展開・撤退計画
version: 0.2
date: 2026-08-01
status: reviewed-plan
---

# Nexus Admin Twin Lab 移行・展開・撤退計画

## 1. 移行対象

Admin Twin LabはOkta、M365、Freshservice、Catoを置換しない。移行対象は、
Nexus Automationの開発・検証・本番昇格プロセスである。

```text
直接的な個別PoC
→ Contract管理されたLab検証
→ Official Conformance
→ Shadow Mode
→ Read-only Production
→ 条件付きMutation
```

## 2. 導入Stage

### Stage 0：Standalone Lab

- Synthetic Dataのみ
- Production Routeなし
- Microcks／Kernel／UI／ScenarioのE2E
- License SentinelをTwin内で完結

### Stage 1：Conformance

- 公式Sandboxを優先
- 本番の場合はRead-only Queryのみ
- 値を保存せずSchema／Header／Behaviorを比較
- Contract ProfileをC4へ昇格

### Stage 2：Shadow Read-only

- 本番Okta GroupとLicense Ledgerを読み取る
- Alert／Ticketは作成せずReportだけ生成
- 4週間、現行手作業結果と比較

### Stage 3：Controlled Notification

- Freshservice Sandboxまたは限定QueueへTicket作成
- Dedupe／Severity／Evidenceを人間がReview
- 誤報率と運用負荷を計測

### Stage 4：Production Read-only Automation

- 週次Scheduleを本番化
- 5%未満Critical Alert
- Optional Early WarningはOwner承認後に有効化
- 自動Group変更やLicense解除は行わない

### Stage 5：Cross-SaaS Expansion

- Box／Zoom／Cato実User数の照合
- Purview Evidence
- Cato Triage

### Stage 6：Conditional Mutation

- Edge Device Rebootだけを候補とする
- Permit、Allowlist、Cooldown、Kill switchを必須化

## 3. Environment Promotion

| Artifact | Dev | Integration | Shared Lab | Conformance | Production Nexus |
|---|---|---|---|---|---|
| Contract | Draft | Reviewed | Approved | Verified | Pinned |
| Scenario | Draft | Automated | Approved | Read-only | Runbook Test |
| Adapter Image | Local | Signed | Signed | Same Digest | Same Digest |
| Credential | Dev | Lab | Lab | Read-only Official | Production Separate |
| Data | Synthetic | Synthetic | Synthetic | Masked Result | Production |

同一Image Digestを昇格し、環境差はTarget RegistryとSecretだけに限定する。

## 4. UC-01 Cutover

### Entry

- G2合格
- Official Okta Schema確認
- Ledger Owner確定
- Freshservice Queue／Field Mapping確認
- 4週Shadow結果一致率99%以上
- False Critical 0件
- Runbook／Kill Schedule確認

### Cutover

1. 最終Ledger Hash確認
2. Target RegistryをProduction Read-onlyへ設定
3. Scheduleを一度Manual実行
4. Evidenceと件数を人間確認
5. 週次Schedule有効化
6. First RunをEnhanced Monitoring

### Exit

- Ticket作成確認
- Dedupe確認
- 手作業Check停止の承認
- Ownerへの引継ぎ

## 5. Rollback

### Trigger

- 誤ったCritical Ticket
- Group件数不完全
- Freshservice重複
- Credential Scope逸脱
- Contract Drift
- Productionへの意図しないmutation

### Procedure

1. Schedule Disable
2. Provider Kill switch
3. Open TicketへRollback Note
4. Target RegistryをLabへ戻す
5. Evidence保全
6. Manual Check再開
7. Root Cause Scenario追加

Rollbackはデータを削除せず、実行状態を`rolled_back`として記録する。

## 6. Data Migration

- Production UserをLabへBulk Copyしない。
- Contract Sampleは匿名化する。
- v0.1 FixtureはSchema Validation後にv0.2 Datasetへ変換する。
- Microcks CatalogはGitから再生成し、Catalog DBを唯一の移行元にしない。
- Scenario VersionとSeedを保持する。

## 7. Freshservice Sandbox併用

利用可能な場合：

- Admin Setting／Workflowの適合確認
- Ticket Field／Status／WebhookのContract確認
- Production IDをHardcodeしないMapping確認

利用しない用途：

- 429／Timeout／Response Lostの任意注入
- Cross-SaaS共有状態
- 大量Synthetic Ticket
- Browser UIの意図的変更

## 8. Microcks撤退

### Trigger

- MongoDB License不承認
- 運用負荷が削減効果を上回る
- 必須Contract Testが不安定
- Security／Community Risk

### Exit

1. Git Contractを凍結
2. Microcks固有DispatcherをInventory
3. Custom Adapter／Test Harnessへ移植
4. Contract TestをCLI／Alternativeへ置換
5. MongoDB Exportと廃棄
6. DNS／Routeを切替
7. Scenario Regression

Kernel、Contract、Scenario、EvidenceはMicrocksに依存させないため、撤退しても
Use Case Workflowは維持できる。

## 9. Ditto／BaSyx撤退

- Canonical ModelをDitto Thing／AASへ完全依存させない。
- Provider ID Mappingを保持する。
- JSON Exportを定期取得する。
- Gate未達ならPoC環境を削除し、Kernel実装を正本とする。

## 10. k3s移行

### Trigger

- 同時5チーム以上
- Namespace分離要求
- Shared Lab SLO 95%超
- Browser Worker水平拡張
- NetworkPolicyの必要性

### Migration

- Composeと同じImage／Configを使用
- PostgreSQL／MongoDBを先にBackup
- Parallel Environment
- Contract／Scenario Import
- DNS切替
- 1週間Rollback保持

## 11. Training／Adoption

対象別に実施する。

- Operator：Scenario実行、Evidence確認、Kill switch
- Contract Author：OpenAPI／Example、Microcks Import
- Developer：Adapter、Canonical Mapping、Contract Test
- Reviewer：Compatibility、Known Gap、Drift
- SRE：Backup、Restore、Patch、Incident

## 12. Program Exit

Admin Twin Labそのものを終了する条件：

- 公式Sandboxが全Use Caseを安全に代替
- Nexus Automationを廃止
- 維持費が回避リスクを上回る

終了時はContract、Scenario、Evidence、ADR、PostmortemをArchiveし、Credential、
DNS、Container、Storageを廃棄証跡付きで削除する。


<!-- END 18_移行・展開・撤退計画.md -->


---

<!-- BEGIN 19_RAID・依存関係台帳.md -->

---
title: Nexus Admin Twin Lab RAID・依存関係台帳
version: 0.2
date: 2026-08-01
status: active-register
---

# Nexus Admin Twin Lab RAID・依存関係台帳

## 1. Risk Register

| ID | Risk | Prob. | Impact | Trigger | Response | Owner |
|---|---|---:|---:|---|---|---|
| R-01 | 製品全体CloneへScope拡大 | M | H | 未紐付けAPI増加 | Contract IDなし実装禁止 | Product Owner |
| R-02 | Twin差異によるFalse Confidence | M | H | Official Drift | C-level表示、Conformance | Architect |
| R-03 | Microcks Stateを正本化 | M | H | Cross-SaaS State投入 | Architecture Test、Review | Architect |
| R-04 | MongoDB SSPL不承認 | M | H | Legal拒否 | CI限定Fallback | Procurement |
| R-05 | Microcks運用負荷増 | M | M | 0.3 FTE超 | G2で継続評価 | Platform Owner |
| R-06 | Contract API変更 | H | H | Monthly Drift | Profile degrade、Release Block | Contract Reviewer |
| R-07 | LabからProduction誤接続 | L | Critical | Denied route | Egress deny、Global Kill | Security |
| R-08 | Production Secret混入 | L | Critical | Secret Scan | Path分離、Revoke | Security |
| R-09 | Synthetic Dataが単純 | M | H | 本番だけで不具合 | Edge Case Generator | QA |
| R-10 | Browser Test脆弱 | H | M | UI Drift | Semantic Locator、Fallback Stop | Automation Owner |
| R-11 | Evidence不完全 | M | H | Hash／Page欠落 | Completeness必須 | Security |
| R-12 | Ticket重複 | M | H | Response Lost | Dedupe＋State Query | Workflow Owner |
| R-13 | SME不足 | M | H | Contract未承認 | Gateに署名必須 | Sponsor |
| R-14 | Purview権限／保持不足 | M | H | API Test失敗 | License／Retention再設計 | M365 SME |
| R-15 | Cato API Rate／Freshness不明 | M | M | Trial結果 | Query Profile／Cache | Cato SME |
| R-16 | Dittoの二重状態 | M | H | PoC Mapping増 | Gate未達で不採用 | Architect |
| R-17 | BaSyx早期導入 | L | M | AAS要件なし実装 | AAS Gate | Architect |
| R-18 | OSS CVE／Abandonment | M | H | Patch停止 | SBOM、Fork／Exit | SRE |
| R-19 | Shared Lab容量不足 | M | M | Disk 70% | Retention／Scale | SRE |
| R-20 | Optional 10% Warningが要件化 | M | L | Owner未承認 | Feature Flag、BR分離 | Product Owner |
| R-21 | Freshservice Sandbox非利用 | M | M | 契約対象外 | Twin＋Read-only API | ITSM Owner |
| R-22 | WebカメラAPIなし | H | M | Device Survey | Browser／PDU Adapter | Device Owner |
| R-23 | AIが推論を事実として表示 | M | H | Review finding | Facts／Inference Schema | AI Owner |
| R-24 | 内製Forkの恒久負担 | L | H | License／Community変化 | Exit優先、FTE承認 | Sponsor |

## 2. Assumption Register

| ID | Assumption | Validation | Owner | Due／Gate |
|---|---|---|---|---|
| A-01 | Okta Group MemberはLicense割当の基準 | App Owner確認 | Okta SME | G0B |
| A-02 | 5%未満がCritical閾値 | User Requirementとして確定 | Product Owner | 確定 |
| A-03 | 10% Early WarningはOptional | 運用Owner判断 | Product Owner | G2前 |
| A-04 | Excel台帳にOwnerと契約数がある | Sample確認 | License Owner | G0B |
| A-05 | Freshservice APIでTicket／Note作成可能 | Contract Test | ITSM Owner | G0B |
| A-06 | Purview Audit Search APIが利用可能 | Permission Test | M365 SME | G0B |
| A-07 | Cato Read API Keyを取得可能 | Scope確認 | Cato SME | G0B |
| A-08 | Shared Labは社内Network限定 | Network設計 | Security | G1 |
| A-09 | 2～3名Core Teamを確保 | Resource Plan | Sponsor | M0 |
| A-10 | Docker ComposeでMVP規模を処理 | Load Test | SRE | G1 |
| A-11 | Microcks ContractがGit Import可能 | PoC | Platform Owner | G0A |
| A-12 | MongoDB内部利用がPolicy適合 | Legal Review | Procurement | G0A |

## 3. Open Issue Register

「未記入」ではなく、解消ActionとGateを持つ現在の未決事項である。

| ID | Issue | Current State | Resolution Action | Owner | Gate |
|---|---|---|---|---|---|
| I-01 | Freshservice Enterprise Sandbox有無 | 契約未確認 | 契約／Admin画面確認 | ITSM Owner | G0B |
| I-02 | Purview API Application Permission | 未試験 | Test AppでRead-only Query | M365 SME | G0B |
| I-03 | Purview保持の当社適用条件 | License／Policy未照合 | Compliance設定確認 | M365 SME | G0B |
| I-04 | Cato API Key Scope | 未確認 | Read-only Key申請 | Cato SME | G0B |
| I-05 | Box／ZoomのBillable User定義 | 未確認 | API／契約書調査 | SaaS Owner | Phase 2 |
| I-06 | Camera代表機種 | 未選定 | 2機種Inventory | Device Owner | G5 |
| I-07 | MongoDB SSPL | Legal未承認 | Use CaseとLicense提出 | Procurement | G0A |
| I-08 | Microcks Shared Resource | 未計測 | PoC Load／Backup | SRE | G0A |
| I-09 | Warning 10% | Design案のみ | Feature Flagの既定を決定 | Product Owner | G2 |
| I-10 | Evidence保持期間 | UC別未確定 | Security／HR／Legal確認 | Security | G3 |
| I-11 | Cato公式API Sandbox適用可否 | Technology Partner向け記載のみ確認 | Catoへ顧客利用可否を照会 | Cato SME | G0B |

## 4. Dependency Register

| ID | Dependency | Type | Needed By | Owner | Failure Response |
|---|---|---|---|---|---|
| D-01 | Okta Read API Access | External | Phase 0B | Okta SME | Official Fixtureで仮進行 |
| D-02 | M365 Test App Registration | External | Phase 0B | M365 SME | Purview Phase延期 |
| D-03 | Cato API Key | External | Phase 4 | Cato SME | Twinのみで先行 |
| D-04 | Freshservice API／Sandbox | External | Phase 2 | ITSM Owner | TwinでMVP、Conformance後追い |
| D-05 | License Ledger Sample | Business | Phase 0B | License Owner | Synthetic Schemaで先行 |
| D-06 | Nexus Governance／Permit | Internal | Phase 1 | Nexus Owner | Stub PermitでLabのみ |
| D-07 | OpenBao／Keycloak | Platform | Phase 1 | Platform | Dev-only SecretでPoC、G1不可 |
| D-08 | Internal Registry／CI | Platform | Phase 1 | DevOps | Local Build、Release不可 |
| D-09 | Legal Review | Governance | G0A | Procurement | Microcks Shared保留 |
| D-10 | Device Network Access | External | Phase 5 | Device Owner | Browser Twinのみ |

## 5. RAID Review

- Delivery Sync：新規Risk／Issue
- Architecture Review：R-02、R-03、R-16、R-17
- Security Gate：R-07、R-08、R-11、R-18
- Steering：High Impact、Resource／Legal
- 月次：Probability／Impact再評価

Closed Itemは削除せず、Closed DateとEvidence Linkを追加する。


<!-- END 19_RAID・依存関係台帳.md -->


---

<!-- BEGIN 20_要件・成果物・テストトレーサビリティ.md -->

---
title: Nexus Admin Twin Lab 要件・成果物・テストトレーサビリティ
version: 0.2
date: 2026-08-01
status: controlled-matrix
---

# Nexus Admin Twin Lab 要件・成果物・テストトレーサビリティ

## 1. Business Requirement

| ID | Requirement | Source | Component | Test | Gate |
|---|---|---|---|---|---|
| BR-001 | Okta App Group Member数を週次取得 | User | Okta Adapter／Workflow | UC01-N-01 | G2 |
| BR-002 | License台帳と比較 | User | Ledger／Reconciliation | UC01-N-02 | G2 |
| BR-003 | 残率5%未満でAlert | User | Severity Engine | UC01-B-01 | G2 |
| BR-004 | Cato、Box、Zoomを初期対象 | User | Contract Profiles | UC01-N-03 | G2 |
| BR-005 | SCIM連携SaaSとの将来三点照合 | User | Provider Extension | UC01-P2-01 | Phase 2+ |
| BR-006 | Okta非Activeを退職Eventとして検知 | User | Okta Event Adapter | UC02-E-01 | G3 |
| BR-007 | Purviewから180日相当を取得 | User | Purview Job | UC02-N-01 | G3 |
| BR-008 | 監査ログをExport／保全 | User | Evidence Service | UC02-N-02 | G3 |
| BR-009 | 不審Sign-inを複数Sourceで調査 | User | Investigator | UC03-N-01 | G6 |
| BR-010 | Cato拠点障害を一次切り分け | User | Cato Twin／Rules | UC04-N-01 | G4 |
| BR-011 | 低Risk機器を条件付き再起動 | User | Edge Executor | UC05-N-01 | G5 |
| BR-012 | 本番Test環境がなくても安全に検証 | User | Admin Twin Lab全体 | SEC-N-01 | G1 |
| BR-013 | API／Webhook／Browserを検証 | User | Microcks／UI／Executor | E2E-N-01 | G2以降 |

## 2. Design Requirement

| ID | Requirement | Rationale | Design／ADR | Test |
|---|---|---|---|---|
| DR-001 | MicrocksをContract Planeに使用 | 自作削減 | ADR-002 | MC-001～10 |
| DR-002 | KernelをState正本とする | Cross-SaaS整合 | ADR-003 | INT-STATE-01 |
| DR-003 | ContractはGit正本 | Drift／再現 | ADR-006 | CI-GIT-01 |
| DR-004 | Failure TwinをMVP必須 | 運用Safety | ADR-016 | S-005～007 |
| DR-005 | Neutral UI既定 | 知財／保守 | ADR-005 | UI-NEUTRAL-01 |
| DR-006 | DittoはGate制 | 過剰設計防止 | ADR-012 | DITTO-POC |
| DR-007 | BaSyxはAAS時のみ | 過剰設計防止 | ADR-013 | BASYX-GATE |
| DR-008 | Valkeyは短期Stateのみ | 正本分離 | ADR-008 | VALKEY-FAIL-01 |
| DR-009 | Freshservice SandboxをOracle候補 | 公式適合 | ADR-014 | FS-CONF-01 |

## 3. Non-functional Requirement

| ID | Requirement | Measure | Test／Evidence | Owner |
|---|---|---|---|---|
| NFR-001 | Production Isolation | Route 0件 | Security Negative Test | Security |
| NFR-002 | Idempotency | 重複Side Effect 0件 | S-007、S-302 | QA |
| NFR-003 | Traceability | Run ID完全連鎖 | Trace Report | SRE |
| NFR-004 | Evidence Integrity | Hash 100%一致 | Evidence Test | Security |
| NFR-005 | Reproducibility | Same Seed→Same Result | Scenario Replay | QA |
| NFR-006 | Reset | 5分以内 | Reset Benchmark | SRE |
| NFR-007 | RPO／RTO | 24h／4h | Restore Drill | SRE |
| NFR-008 | Contract Freshness | 月次Drift | Microcks Conformance | Contract Reviewer |
| NFR-009 | Secret Protection | Finding 0件 | Secret Scan | Security |
| NFR-010 | Supply Chain | Signed Image＋SBOM | Release Bundle | DevOps |
| NFR-011 | Accessibility Locator | Semantic Locator優先 | Browser Test | UI Owner |
| NFR-012 | Completeness | PartialからCritical判定しない | UC01-F-01 | Workflow Owner |

## 4. Requirement→Document

| Requirement Group | Primary Document | Supporting Document |
|---|---|---|
| Business／Scope | 01 構想書 | 02、03 |
| Roadmap／Gate | 02 ロードマップ | 11、19 |
| Architecture | 04 基本Architecture | 15、12 |
| Contract | 05 互換性・契約 | 13、22 |
| Data／Event | 06 共通Data | 08 |
| Provider | 07 Twin別 | 13 |
| Security | 09 Security | 17 |
| Test | 10 Test | 20 |
| Operations | 16 SRE | 18 |
| Supply Chain | 17 License | 15 |

## 5. UC-01 Detailed Acceptance Mapping

| Test ID | Case | Requirement | Expected Artifact |
|---|---|---|---|
| UC01-N-01 | 3 Group複数Page取得 | BR-001/004 | API Transcript |
| UC01-N-02 | Ledger比較 | BR-002 | License Snapshot |
| UC01-B-01 | 4.999% | BR-003 | Critical Ticket |
| UC01-B-02 | 5.000% | BR-003 | Criticalなし |
| UC01-F-01 | Page 2 Failure | NFR-012 | Incomplete／判定停止 |
| UC01-F-02 | 429 | DR-004 | Retry Log |
| UC01-F-03 | Response Lost | NFR-002 | Ticket 1件 |
| UC01-D-01 | Ledger欠落 | BR-002 | Data Quality Ticket |
| UC01-C-01 | Official Okta Schema | NFR-008 | Microcks Result |
| UC01-S-01 | Production Route | NFR-001 | Deny Audit |

## 6. Optional Requirement

10% Early Warningはユーザーの必須要件ではなく、運用上の追加案である。

| ID | Option | Default | Approval |
|---|---|---|---|
| OPT-001 | 10%以下でEarly Warning | Disabled | License Owner／Product Owner |
| OPT-002 | 解消時Ticket自動Close | Disabled | ITSM Owner |
| OPT-003 | SaaS側Orphan自動削除 | Prohibited | 別Project／Security Gate |

## 7. Change Impact

Requirement変更時は以下を同一PRで更新する。

- Requirement Matrix
- Contract Profile
- Scenario／Test
- Architecture／ADR
- Backlog
- Gate Criteria
- Runbook

Requirement IDなしの機能追加をRelease対象にしない。


<!-- END 20_要件・成果物・テストトレーサビリティ.md -->


---

<!-- BEGIN 21_総点検報告書.md -->

---
title: Nexus Admin Twin Lab v0.1→v0.2 総点検報告書
version: 0.2
date: 2026-08-01
status: completed-review
---

# Nexus Admin Twin Lab v0.1→v0.2 総点検報告書

## 1. 点検目的

v0.1の15文書について、空文書、Templateだけの文書、計画要素の漏れ、文書間矛盾、
実装不能な抽象論、OSS採用調査の未反映がないかを総点検し、v0.2へ是正した。

## 2. 点検方法

1. 全Markdownの文字数、Heading、Code Fence、Frontmatterを機械確認
2. 未完了・保留・仮置きを示すマーカーを検索
3. 構想、Scope、Schedule、Resource、Cost、Risk、Quality、Operations、Migration、
   Procurement、Traceabilityの計画Complete Check
4. Architecture、Data、Security、Test、Backlogの横断整合性確認
5. Microcks、Ditto、BaSyx、Freshservice Sandbox等を公式Sourceで再確認
6. v0.2生成後に同じ機械検査を再実行

## 3. v0.1の文書実体

- 15文書すべてに本文があり、空文書は**0件**だった。
- 未完了・保留を示す仮マーカーを含む文書は**0件**だった。
- したがって「Templateしかない」という問題はなかった。
- 一方、計画書として必要な横断領域が独立文書化されておらず、実行段階で
  判断が分散する問題があった。

## 4. 主要Findingと是正

| Severity | Finding | v0.2是正 |
|---|---|---|
| High | OSS調査がArchitectureへ未反映 | Microcks採用、Ditto/BaSyx Gateを文書化 |
| High | Microcksと独自Kernelの責務不明 | Contract Plane／Behavior Planeを分離 |
| High | 運用設計が不足 | SLO、Monitor、Backup、Patch、Incidentを追加 |
| High | OSS License／Supply Chain未定義 | BOM、SSPL、SBOM、署名、CVE SLAを追加 |
| High | Migration／Rollback／Exit不足 | Shadow、Cutover、Rollback、Component Exitを追加 |
| High | RAID／Dependencyが分散 | Active Registerを追加 |
| High | Requirement→Test追跡なし | Traceability Matrixを追加 |
| Medium | Redis案のLicense変化未考慮 | Valkeyへ変更 |
| Medium | Freshservice公式Sandboxの位置付けなし | Conformance Oracleとして追加 |
| Medium | Microcks MongoDB依存の見落とし | SSPL Legal GateとFallbackを追加 |
| Medium | Phase GateとCritical Pathが弱い | G0A/G0Bを分離しCritical Pathを追加 |
| Medium | Cost／FTE／RACIが粗い | Project PlanへRangeとRACIを追加 |
| Medium | Ditto/BaSyxを過剰採用する可能性 | Quantitative Gateを追加 |
| Medium | 10% Warningが必須要件のように見える | Optional Featureとして分離 |
| Medium | Source MemoにURL／Versionなし | Source Registerへ改訂 |
| Low | ADRがDecisionだけでContext不足 | Context、Consequence、Revisitを追加 |
| Low | RepositoryにMicrocks／Supply Chain構造なし | Folder／CIを改訂 |

## 5. 文書別レビュー

| v0.1文書 | 内容有無 | 主な評価 | v0.2対応 |
|---|---|---|---|
| 00 README | 有 | 15文書案内は有効 | 24文書登録簿へ拡張 |
| 01 構想 | 有 | 目的・Scopeは明確 | OSS方針とKPIを追加 |
| 02 Roadmap | 有 | Phaseは妥当 | Microcks PoC、Gate、Critical Path追加 |
| 03 Project Plan | 有 | 体制概略あり | RACI、Cost、Benefit、Dependency強化 |
| 04 Architecture | 有 | Kernel中心案は妥当 | Microcks Plane、Valkey、MongoDB追加 |
| 05 Contract | 有 | Fidelity定義は有効 | Git/Microcks Lifecycle強化 |
| 06 Data/Event | 有 | Canonical Modelは有効 | Data Ownership、Completeness追加 |
| 07 Twin別 | 有 | UC範囲は具体的 | 実装Mode、OSS責務を追加 |
| 08 Scenario | 有 | Failure Catalogは有効 | Microcks連携、Coverageを追加 |
| 09 Security | 有 | 基本境界は有効 | Microcks、Supply Chain、SSPLを追加 |
| 10 Test | 有 | Acceptanceは具体的 | Microcks／Conformance Layer追加 |
| 11 WBS | 有 | Taskは存在 | Microcks PoC、Critical Path、依存追加 |
| 12 ADR | 有 | Decision一覧として有効 | Revisit条件を追加 |
| 13 Source Memo | 有 | 要約は有効 | URL、Version、未解決Source追加 |
| 14 Repository | 有 | 基本構造は有効 | Microcks、Adapter、SBOMを追加 |

## 6. 新設文書

- 15 OSS採用評価・統合設計
- 16 運用・SRE設計
- 17 OSSライセンス・調達・供給網計画
- 18 移行・展開・撤退計画
- 19 RAID・依存関係台帳
- 20 要件・成果物・テストトレーサビリティ
- 21 総点検報告書
- 22 Phase 0 Contract Discovery実行計画
- 23 変更履歴

## 7. 整合性是正

- Redis表記をValkeyへ統一した。
- MicrocksはContractの正本ではなく、Gitを正本とした。
- Microcks StateとPostgreSQLの二重正本を禁止した。
- 5%未満Criticalを必須要件とし、10% WarningをOptionalにした。
- Freshservice SandboxのIDをEnvironment間で同一視しない設計にした。
- Cato／EdgeでDitto／BaSyxを自動採用せずGate制にした。
- Async Minion／KafkaをMVPから外し、NATSとの重複を避けた。

## 8. 残存する意思決定

文書の空白ではなく、Phase 0で証拠を取得して決めるGovernance Itemである。

1. Microcks G0A採否
2. MongoDB SSPL社内利用可否
3. Freshservice公式Sandbox利用可否
4. Purview API権限・保持条件
5. Cato API Key Scope／Rate Limit
6. Box／Zoom Billable User定義
7. Edge対象機器
8. 10% Early Warningの有効化
9. Evidence保持期間

各項目はRAID台帳にOwnerとGateを設定済みである。

## 9. 総合判定

**v0.2は、Discovery着手とG0A/G0B審査に使用できる計画・基本設計の水準に達した。**

ただし、詳細設計・実装を無条件に承認する文書ではない。Microcks PoC、Legal Review、
公式Read-only Contract Captureを完了し、G0A／G0Bを通過してからPhase 1へ進む。

## 10. 機械検査

最終ZIP生成時に以下を自動検査し、`VALIDATION_REPORT.txt`へ結果を出力する。

- 24 Markdown文書の存在
- Frontmatter Version 0.2
- 空文書なし
- 最低文字数
- 仮置きマーカーなし
- Code Fence偶数
- Document Manifest／SHA-256
- Integrated Markdown生成
## 11. 最終Validation結果

- Markdown文書：24／24
- Frontmatter Version：全件0.2
- 空文書：0件
- 未完了・保留の仮マーカー：0件
- Code Fence不整合：0件
- Validation Error：0件
- Validation Warning：0件

詳細は`VALIDATION_REPORT.txt`と`DOCUMENT_MANIFEST.json`に記録する。



<!-- END 21_総点検報告書.md -->


---

<!-- BEGIN 22_Phase_0_Contract_Discovery実行計画.md -->

---
title: Nexus Admin Twin Lab Phase 0 Contract Discovery実行計画
version: 0.2
date: 2026-08-01
status: execution-ready
---

# Nexus Admin Twin Lab Phase 0 Contract Discovery実行計画

## 1. 目的

製品全体を調査せず、UC-01～05に必要なAPI、Webhook、UI、状態、Rate Limit、
権限を証拠付きで確定する。Phase 0AのMicrocks PoCとPhase 0BのProvider調査を
並行し、4週間でG0A／G0B判断材料を揃える。

## 2. 期間

| Week | Phase 0A | Phase 0B |
|---|---|---|
| 1 | Microcks起動、Okta REST | UC確認、Access申請 |
| 2 | GraphQL、Stateful、Webhook | Okta／Freshservice Capture |
| 3 | Git Import、Contract Test | Purview／Cato Capture |
| 4 | Backup、Security、Legal | UI Map、Profile、Scope Freeze |

## 3. Stakeholder Session

| Session | Attendee | 主要Agenda | Output |
|---|---|---|---|
| UC-01 | License Owner、Okta、ITSM | Counting Rule、閾値、Ledger | Business Rule |
| UC-02 | HR、Okta、M365、Security | Trigger、期間、Evidence | Event／Query Contract |
| UC-03 | Security Ops、Identity、Cato | Evidence Source、禁止操作 | Investigation Schema |
| UC-04 | Network Ops、Cato | 障害分類、鮮度、Escalation | Cato Query Map |
| UC-05 | Device Owner、Security | 対象、Health、Restart | Device Adapter Scope |
| Platform | Architect、SRE、Security | Microcks、Mongo、Network | G0A Decision |

## 4. Contract Capture手順

1. Business ActionをCanonical Actionとして定義
2. 公式DocumentのOperationを特定
3. Required Permission／Licenseを記録
4. Read-onlyまたは公式SandboxでSampleを取得
5. 個人情報・SecretをMask
6. Schema／ExampleをGitへ保存
7. Pagination／Rate／Errorを記録
8. MicrocksへImport
9. Mock EndpointをExecutorから呼出
10. Custom Adapter Testを定義
11. Known GapとSource DateをProfileへ記録
12. SME Review

## 5. Contract Capture Record

各Operationに以下を記入する。

| Field | 内容 |
|---|---|
| Contract ID | 一意ID |
| Use Case | UC-01～05 |
| Provider／Version | 製品とProfile |
| Method／Operation | REST／GraphQL |
| Path／Query | Endpoint |
| Authentication | Scope／Role、Secret値なし |
| Request／Response Schema | Git Path |
| Pagination | Header／Cursor |
| Rate Limit | Limit、Header、429 |
| Async | State、Polling、Callback |
| Side Effect | none／mutation |
| UI Mapping | Menu／Screen／Action |
| Audit Side Effect | Log／Event |
| Evidence | Capture Hash |
| Known Gap | 未再現範囲 |
| Source URL／Date | 公式Source |
| Reviewer | SME |

## 6. Read-only Access Matrix

| Provider | Desired Access | 禁止 |
|---|---|---|
| Okta | Groups、Users、System Log Read | Group変更、Deactivate |
| M365 | Audit Query Read | Account／Policy変更 |
| Freshservice | Sandbox優先、Ticket Schema | Production大量Ticket |
| Cato | 公式Sandbox可否確認、Snapshot／Metrics／Events／Audit Read | Mutation |
| Box／Zoom | User／License Read | User変更 |

CredentialはConformance Zoneへ置き、Lab／Microcksへ保存しない。

## 7. UI Capture

Browser操作のため、画像をコピーするのではなくInteractionを記録する。

- Information Architecture
- Menu Name
- Accessible Name
- Search／Filter
- Pagination
- Confirmation
- Async Loading
- Error Banner
- Session Expiry
- Audit反映

画面録画／Screenshotを保存する場合は機密区分を付与し、Compatibility UIへ素材を転用しない。

## 8. UC-01 Business Rule確定事項

- Counting対象：Active Group Member
- Inactive／Suspendedの扱い
- Group Nested Membershipの扱い
- 契約数のEffective Date
- 5%未満Critical
- 5.0%ちょうどはCriticalではない
- 10% Early WarningはOptional
- Ledgerが不完全なら判定停止
- Ticket Dedupe Key
- 解消時のClose方針

## 9. Microcks PoC Artifact

- `okta-groups-openapi.yaml`
- `cato-schema.graphql`
- `freshservice-ticket-openapi.yaml`
- Stateful Dispatcher例
- Webhook／Callback例
- Git Import Script
- Contract Test Result
- Backup／Restore Log
- Resource Usage
- Security／License Review

## 10. Data Handling

- 実ValueはCapture直後にMask
- UPNは`userNNN@example.test`
- Provider IDはSyntheticへ置換
- IPはDocumentation Rangeを使用
- Contract Quantityは必要な場合にRange化
- Raw CaptureはConformance Zoneで短期保持後削除
- HashとSchemaだけをLabへ持込

## 11. Exit Criteria G0A

- Microcks PoC 10項目完了
- MongoDB Legal判断
- Shared／CI構成決定
- Git Import再現
- Backup／Restore
- Security Review
- Go／Conditional Go／No-Go決定

## 12. Exit Criteria G0B

- UC-01全Contract確定
- UC-02～05のMVP Contract Boundary確定
- Source Register更新
- Compatibility Profile初版
- UI Interaction Map
- Synthetic Data Policy
- RAID更新
- Phase 1 Backlog Ready
- Product Owner／SME署名

## 13. Deliverable Review Checklist

- OperationがUse Caseへ紐付く
- 使わないAPIを収集していない
- Sampleが匿名化されている
- Permissionが最小
- Pagination／Errorがある
- Official Source Dateがある
- MicrocksでImportできる
- Known Gapが空でない、または「確認済みなし」と明記
- Test Caseがある

## 14. No-Go条件

- Production mutationなしではContractを確認できない
- LegalがMongoDB利用を拒否しFallbackも価値不足
- MicrocksがGraphQL／Webhook／Contract Testの必須条件を満たさない
- UC-01 Counting RuleをBusiness Ownerが確定できない
- Purview／Cato等のAccessが将来も取得不能

No-GoはProgram中止を意味せず、対象OSSまたはUse Caseの設計を変更する。


<!-- END 22_Phase_0_Contract_Discovery実行計画.md -->


---

<!-- BEGIN 23_変更履歴.md -->

---
title: Nexus Admin Twin Lab 変更履歴
version: 0.2
date: 2026-08-01
status: released
---

# Nexus Admin Twin Lab 変更履歴

## v0.2 — 2026-08-01

### Architecture

- MicrocksをContract & Simulation Planeとして追加
- Admin Twin KernelをBehavior／State／Evidence Planeとして明確化
- Microcks Stateful Mockの利用境界を定義
- Microcks用MongoDBを追加し、SSPL ReviewをGate化
- Redis候補をValkeyへ変更
- Async Minion／KafkaをMVPから除外
- Eclipse DittoをCato／Edgeの条件付きPoCへ変更
- Eclipse BaSyxをAAS要件時のみの候補へ変更
- Freshservice公式SandboxをConformance Oracleへ位置付け
- Cato公式API Sandboxの当社利用可否をPhase 0確認事項へ追加

### Planning

- Phase 0を0A Microcks PoCと0B Contract Discoveryへ分割
- Critical Pathを追加
- RACI、FTE、Cost Range、Benefitを強化
- G0A～G7 Gateを再定義
- 2026年内はUC-01 MVPへ集中

### Design

- Data Ownership Matrixを追加
- Complete／Partial／Unknownを追加
- Runtime Modeを5種類に整理
- ProviderごとのMicrocks／Adapter／Kernel責務を明記
- Optional 10% Warningを必須5% Alertから分離
- Freshservice Environment ID Mappingを追加

### Security／Operations

- Microcks固有Security Controlを追加
- OSS BOM、SBOM、Image Signing、CVE SLAを追加
- MongoDB Fallbackを追加
- SLO、Monitoring、Backup、Restore、Patch、Incidentを追加
- Migration、Shadow、Cutover、Rollback、Exitを追加

### Governance

- RAID台帳を追加
- Requirement Traceabilityを追加
- ADRへContext／Consequence／Revisitを追加
- Official Source URL／Version Registerへ改訂
- Phase 0実行計画を追加

### Quality Review

- v0.1の15文書に空文書・仮置き本文がないことを確認
- 計画領域の不足9分野を新設・補強
- 24文書のv0.2体系へ拡張
- Validation ReportとSHA-256 ManifestをReleaseへ追加

## v0.1 — 2026-08-01

初版。構想、Roadmap、Project Plan、Architecture、Contract、Data、Twin、Scenario、
Security、Test、WBS、ADR、Source Memo、Repository設計を作成。


<!-- END 23_変更履歴.md -->

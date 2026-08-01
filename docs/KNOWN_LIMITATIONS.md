# 既知制約

## 互換性

- S4は定義済み6 Capabilityの公開仕様互換であり、製品全体の完全クローンではありません。
- 実テナント、公式Sandbox、非公開API、未文書化挙動は確認していません。
- テナント固有Feature Flag、契約プラン、Custom Field、PolicyはSynthetic Profileです。
- UIは操作体系と情報構造を再現し、ピクセル単位の一致を保証しません。
- ベンダーロゴ、公式CSS、JavaScript、画像素材は含みません。
- Public document更新後にCorpusが自動追従するわけではありません。再調査とProfile更新が必要です。

## 機能

- UC-01は本実装済みです。
- Purviewは非同期Audit Searchの対象サブセットまでです。UC-02の180日Evidence Package全工程は後続です。
- Catoは監視・一次調査用サブセットで、設定mutationは実装していません。
- 不審サインイン調査WorkflowとEdge Device Restartは未実装です。
- OktaからCato／Box／Zoomへの完全なSCIM Engineは未実装です。
- 内蔵週次Schedulerはなく、外部Orchestratorまたはcronを前提とします。

## Platform

- Outboxは実装済みですがNATS Publisherは未接続です。
- Valkey分散Lockは未接続です。
- Filesystem Evidenceのみ実装し、S3 BackendはSkeletonです。
- API KeyとMemory Permitはラボ用で、企業SSO／Nexus Authorization Authorityの代替ではありません。
- Docker Compose資産は生成済みですが、Dockerのない成果物生成環境ではRuntime未実証です。
- Microcks Runtime、PostgreSQL Container、NATS、ValkeyはDocker Gateで確認します。
- CycloneDX 1.6の直接依存SBOMは生成済みですが、全推移依存のCVE監査は未実施です。

## 正しい表示

```text
Public-spec verified:       Yes
Synthetic behavior tested:  Yes
UI interaction tested:      Yes
Failure behavior tested:    Yes
Live tenant verified:       No
```

Live tenant verificationは任意です。未実施であることをKnown Gapとして表示し、
Admin Twin Labの起動・S4受入を妨げる必須条件にはしません。

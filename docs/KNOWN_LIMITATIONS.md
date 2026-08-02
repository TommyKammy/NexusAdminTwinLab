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

- Outbox PublisherとValkey分散Lockは実装・Colima検証済みですが、単一Host Compose構成です。
- Filesystem Evidenceのみ実装し、S3 BackendはSkeletonです。
- API Keyとprocess-local Memory Permitはラボ用で、企業SSO／中央Authorization Authorityの代替ではありません。
- Mac Studioの専用Colima ARM64 profileでのみRuntimeを実証しており、x86_64／multi-host構成は未検証です。
- Microcks 1.14.0はvalidation-onlyです。最新安定版imageにCritical findingが残るため、通常UATでは停止します。
- Release-runtimeのCritical findingは0です。Python 3.13 High 3件は未使用code pathと補償統制を根拠に`RA-2026-08-02-01`で修正版image公開時まで承認されています。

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

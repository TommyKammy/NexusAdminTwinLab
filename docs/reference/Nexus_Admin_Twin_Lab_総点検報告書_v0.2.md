> [!WARNING]
> **旧計画資料・正本ではありません。** Live read-only conformanceを必須とする記述は失効しています。現行正本はリポジトリ直下の`README.md`、`docs/PUBLIC_SPEC_S4.md`、`docs/IMPLEMENTATION_STATUS.md`です。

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


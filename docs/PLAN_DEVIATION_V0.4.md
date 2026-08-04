# 計画書v0.2からの実装方針変更

## 変更理由

Admin Twin Labは実Okta、Freshservice、Microsoft 365、Catoへ触れられないことを
前提に構築するため、Live Read-only Conformanceを必須Gateにすると構想と矛盾します。

## 変更内容

| v0.2 | v0.4 |
|---|---|
| 実環境Read-only ContractをGate候補 | S5の任意追加 |
| Neutral Portal中心 | Lab Control＋7 Product Admin Surface |
| API Mock中心 | UI＋API＋Webhook＋State＋Failure Clone |
| Contractの一部を手書き | Runtime OpenAPI Export＋Golden Corpus |
| Known Gap横断管理 | Provider別Known Gap |
| 実テナント差分を主評価 | Public Specification S4を主評価 |

## 維持した原則

- Canonical StateをMicrocksに置かない
- API-first／Browser-fallback
- Audit-before-side-effect
- Permitを持つExecutorのみがmutation
- Scenario as Code
- Evidence by Default
- Production Isolation

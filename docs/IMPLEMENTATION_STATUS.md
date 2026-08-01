# 実装状況 v0.4.0

## リリース判定

**Wave 1 / UC-01：Synthetic E2E合格。定義済み6 CapabilityはPublic-Spec S4 Gate合格。**

実テナント照合は行っておらず、S5とは表明しません。S5は将来の任意検証です。

## Capability Matrix

| Capability | 状態 | 評価範囲 |
|---|---|---|
| Canonical State | 完了 | SQLite E2E、PostgreSQL Migration |
| Scenario／Fault／Evidence | 完了（Wave 1） | 8 Scenario、改ざん検出 |
| Okta Directory | S4 | Users、Groups、Members、Apps、Logs、Rate limits |
| Okta Event Hooks | S4 | Verify、LogEvent風Payload、Timeout、Retry、Duplicate |
| Freshservice Tickets | S4 | Ticket、Numeric state、Note、Dedupe、Response Lost |
| Freshservice Webhooks | S4 | Workflow条件、15秒、4回Retry、Delivery Log |
| Microsoft Admin Surfaces | S4 subset | M365／Entra／Intune／Purview、Graph/OData |
| Cato Monitoring | S4 subset | Snapshot、Metrics、Events、Audit GraphQL |
| License Ledger | 完了 | XLSX／CSV、Atomic Validation |
| License Sentinel | 完了 | 5%境界、Shortage、Recovery、Dedupe |
| Vendor Admin UI | 完了（対象Surface） | 7 SurfaceをChromiumでNavigation／検索／Known Gaps／Purview Query評価 |
| Golden Contract Corpus | 完了 | 27 official sources、6 S4 capabilities、4 Provider Manifest、197 provenance checks |
| Contract Export | 完了 | Runtime OpenAPIからProvider別出力 |
| Microcks | 統合資産のみ | RuntimeはDocker Gate |
| PostgreSQL | Migration完了 | Container RuntimeはDocker Gate |
| NATS／Valkey | Composeのみ | Publisher／Lock未接続 |
| Keycloak／OpenBao | 未実装 | Hardening Phase |
| Live tenant verification | 任意・未実施 | S5のみ |

## S4の対象

S4は製品全体ではなく、以下のCapability単位です。

1. `okta.event-hooks`
2. `okta.directory`
3. `freshservice.tickets`
4. `freshservice.webhooks`
5. `microsoft.admin-surfaces`
6. `cato.monitoring`

対象外機能までS4とみなさないでください。詳細は`contracts/source-register.yaml`と
`docs/compatibility/*-known-gaps.md`を参照します。

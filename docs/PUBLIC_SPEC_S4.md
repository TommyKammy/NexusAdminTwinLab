# Public-Spec Compatibility Level S4

## 定義

| Level | 定義 |
|---|---|
| S0 | 独自想定だけで実装 |
| S1 | 公式Helpに基づく情報構造／操作 |
| S2 | 公式API Referenceに基づくWire Schema |
| S3 | 公式Example／Metadata／GraphQL例をGolden Fixture化 |
| S4 | 複数公式資料でCapabilityを裏付け、Wire・Behavior・UI・Failureを自動試験 |
| S5 | 実テナントまたは公式Sandboxと照合 |

本プロジェクトはS4を必須の最高到達点とし、S5を任意とします。

## Corpus構造

```text
contracts/
├── source-register.yaml
├── runtime-public-spec.openapi.yaml
├── okta-twin.openapi.yaml
├── freshservice-twin.openapi.yaml
├── microsoft-graph-twin.openapi.yaml
├── cato-twin.graphql
├── <provider>/corpus-manifest.yaml
├── <provider>/profiles/public-spec-v1.yaml
├── <provider>/known-gaps.md
├── <provider>/examples/
└── <provider>/errors/
```

## S4判定規則

- Authorityは公式Vendor／公式Vendor GitHubのみ
- Capabilityごとに2件以上の公式資料
- 参照Source IDが存在する
- 実装RouteがRuntimeに存在する
- Source、Profile、Golden Artifactに`captured_at`とSource IDを付与
- Profileに`level: S4`と`live_tenant_verified: false`
- Provider別Known Gapが明示される
- Wire、Behavior、UI、Failureの各試験が通る

## 表明の単位

S4は製品単位ではなくCapability単位です。未実装のAPI、Portal、Workflowまで
S4と主張しません。

## v0.5.0判定結果

- 公式Source: 27
- Capability: 6
- Provider Corpus Manifest: 4
- Corpus checks: 197/197 PASS
- Runtime checks: 59/59 PASS
- Parsed contract assets: 22
- Mounted API operations: 59

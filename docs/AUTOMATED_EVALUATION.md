# 自動評価設計 v0.5.0

## Gate

| Gate | 条件 |
|---|---|
| Compile | 全Pythonモジュールがcompileallに合格 |
| Corpus | YAML／JSONを再帰解析、公式ドメイン、出典ID整合 |
| S4 | 各Capabilityに複数公式出典、実装Route、Known Gap |
| Contract Export | Runtime OpenAPIからProvider別OpenAPIを再生成 |
| Wire | Okta／Freshservice／Graph／CatoのEnvelope（422 validationを含む）、Header、Pagination |
| Behavior | Okta／Freshservice Webhook Retry、Purview Async、Fault |
| UI | 7 Admin Surfaceを実Chromiumで実行 |
| Workflow | 8 UC-01 Scenario |
| Idempotency | Critical重複Ticketなし、Response Lost安全回復 |
| Evidence | 正常時VALID、欠落・追加・checksum不一致時INVALID（同梱manifestは未署名） |
| Migration | upgrade → downgrade → upgrade、新テーブルを検査 |
| HTTP | Uvicorn factoryを実socketで起動 |
| Coverage | 80%以上 |
| Performance | Synthetic SQLite p95 5秒以内（Smoke Gate） |
| Security | Production Secret／Identity混入検査 |

## S4 Capability Assertions

- Compatibility modeは`public-spec`
- Live tenantは必須でなく`false`
- Source RegisterのAuthorityが公式Vendor
- Capabilityごとに2件以上の独立した公式資料
- 宣言された実装RouteがFastAPI Runtimeへ存在
- Golden ExampleとProvider ErrorがParse可能
- Provider ProfileにLevel、Behavior、Known Gapが存在
- 7 Surfaceが独立Routeで起動し、同じCanonical Stateを表示

## 実行

```bash
bash scripts/run_evaluation.sh
```

主な個別コマンド：

```bash
PYTHONPATH=src python scripts/export_public_spec_contracts.py
PYTHONPATH=src python scripts/validate_contracts.py
PYTHONPATH=src python scripts/evaluate_s4.py
PYTHONPATH=src python -m pytest --cov=nexus_admin_twin_lab --cov-report=term-missing
PYTHONPATH=src python scripts/capture_admin_surfaces.py
```

Chromium試験では実HTML／CSS／JavaScriptを実行し、FetchをFastAPI TestClientへ
ブリッジします。Uvicorn実HTTP socketは別試験で検証します。

## v0.5.0実行結果

- Corpus provenance: **197/197 PASS**
- S4 runtime: **59/59 PASS**
- Pytest: **53/53 PASS**
- Coverage: **86.96%**
- UC-01 scenario: **8/8 PASS**
- Evidence packages: **8/8 PASS**
- Admin Surface: **7/7を実Chromiumで操作**
- Synthetic SQLite performance smoke: **p95 0.0428秒**

ブラウザ試験は初期表示だけでなく、製品別ナビゲーション、Okta People検索、
Freshservice Ticket表示、Known Gapsダイアログ、Purview非同期Audit Searchの作成・完了まで実行します。

# Changelog

## 0.5.0-colima-validated-rc1 — 2026-08-02

- 専用Colima ARM64環境でPostgreSQL、Valkey、NATS JetStream、非root app／publisher、localhost gatewayを統合
- PostgreSQL transactional outboxをNATS JetStream PubAck後にcommitするpublisherを追加
- owner token、TTL heartbeat、Lua compare-delete、PostgreSQL冪等性を持つValkey workflow lockを追加
- Microcks 1.14.0で8 contract assetをimportし、実adapter contract test 2/2を実行
- Container stackに対する7 Admin SurfaceのChromium E2E、trace、screenshot、console検証を追加
- PostgreSQL backup／restore、Compose restart後のDB／JetStream／Evidence永続化を実証
- Runtime egress遮断、API key／permit negative test、secret scan、pip-audit、CycloneDX、Grype、license inventoryを実施
- FastAPI 0.141.1／Starlette 1.3.1、Python 3.13 Alpine、最小化gatewayへ更新
- Release-runtime Critical CVE 0。Python 3.13 High 3件はRA-2026-08-02-01を適用

## 0.4.0 — 2026-08-01

- 実テナントConformanceを必須Gateから削除し、`public-spec`を既定モード化
- 27件の公式公開出典と6件のS4 Capabilityを持つGolden Contract Corpus
- Okta Event Hookの3秒Timeout、4xx非再試行、5xx／Timeout最大1回再試行
- Freshservice Webhookの15秒Timeout、2xx／3xx成功、3・5・9・17分再試行
- Okta／Freshservice固有Error Envelope
- Okta／Freshservice／M365／Entra／Intune／Purview／CatoのAdmin Surface
- Microsoft Graph／ODataとPurview非同期Audit Queryサブセット
- Cato GraphQL monitoringサブセット
- Runtime OpenAPIからProvider別Contractを再生成するExporter
- Provider別Corpus Manifest／Known Gaps、Source・Artifact取得日、Compatibility Manifest、S4 Evaluator
- 全Admin Surfaceを実ChromiumでNavigation／検索／Known Gaps／Purview Queryまで評価・撮影する試験
- 197件のCorpus provenance check、55件のRuntime S4 assertion、33件の回帰試験

## 0.3.0 — 2026-08-01

- Wave 1 runnable codebase
- Canonical state, Scenario and Fault engine
- Okta, License Ledger and Freshservice twins
- License Capacity Sentinel
- Evidence package and hash verification
- Neutral admin portal
- OpenAPI／AsyncAPI／GraphQL assets
- Optional Microcks 1.14.0 Compose
- SQLite／PostgreSQL support and Alembic migration
- 8 automated MVP scenarios
- API, CLI, HTTP socket and Chromium tests

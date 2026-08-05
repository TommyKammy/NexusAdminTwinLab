# 要件トレーサビリティ v0.5.0 Colima Validated RC

| Requirement | Implementation | Test／Evidence |
|---|---|---|
| 実環境非依存 | `compatibility_mode=public-spec` | S4 evaluator |
| Live Conformance任意 | `live_conformance_required=false` | compatibility API test |
| 公式出典Corpus | `contracts/source-register.yaml` | recursive contract validation |
| Provider別Known Gap | `docs/compatibility/` | S4 evaluator |
| Okta Directory UI/API | `okta.py`／vendor surface | API＋Chromium test |
| Okta Link Pagination | `_link_header`／Okta Service | S4 public contract test |
| Okta Error Envelope | `app.py` handler | 404／429 assertion |
| Okta Event Hook Retry | `webhooks.py` | timeout／5xx／4xx／duplicate test |
| Freshservice Ticket Wire | `freshservice.py` | numeric status／priority test |
| Freshservice Retry Schedule | `webhooks.py` | 0,180,300,540,1020 assertion |
| Microsoft Graph OData | `microsoft.py` | users／nextLink test |
| Purview Async Query | `microsoft.py` | notStarted→running→succeeded |
| Cato GraphQL subset | `cato.py` | 4 query operation test |
| 7 Admin Surfaces | `vendor.html/js/css` | real Chromium test |
| Okta App group count | `OktaTwinService.list_group_users` | 8 Scenario |
| Activeのみ集計 | `_active_group_member_count` | inactive-members-excluded |
| Excel台帳 | `ledger.py` | valid／invalid import test |
| 5%未満Alert | `calculate_capacity_severity` | 5.000／4.999 test |
| Ticket Dedupe | `_upsert_ticket` | repeated critical test |
| Response Lost | after-fault＋dedupe | response-lost Scenario |
| Evidence | `EvidenceService` | manifest／checksum整合、欠落・追加・内容変更test |
| Contract Runtime一致 | export＋validate scripts | 59 mounted operations |
| Transactional Outbox | `outbox_publisher.py` | outage recovery／PubAck／same-ID dedupe |
| Distributed Lock | `workflow_lock.py` | 20 HTTP concurrency／TTL／wrong-owner release |
| Container Browser | `container_browser_gate.py` | 7 surfaces／trace／screenshots／0 console errors |
| Runtime Isolation | internal Compose network／localhost gateway | 4/4 production vendor hosts blocked |
| Recovery | PostgreSQL custom dump／named volumes | 8 table counts／DB・JetStream・Evidence persistence |
| Supply Chain | secret scan／pip-audit／Syft／Grype | runtime Critical 0／CycloneDX／license inventory |

# セキュリティ境界

## 実装済み

- Synthetic `.test` identity
- `public-spec`既定、`live_tenant_verified=false`
- API Keyによるmutation保護モード
- Environment／Provider／Operation／Target／Scenarioに拘束されたLab Permit
- Audit-before-side-effect
- Correlation ID
- Ticket Dedupe Key
- Evidence SHA-256
- Production hostname denylist設定
- 本番Credentialを含まない配布物
- Product-specific Error Envelope
- Provider別Known Gaps

## Lab単体の受入条件

1. 実SaaSへの接続なしで全必須試験が完了する
2. Synthetic Data以外が混入していない
3. Public Specification Corpusが公式ドメインのみを参照する
4. S4 Capabilityごとに複数の公式出典がある
5. Failure、Idempotency、Evidence、Browser Gateに合格する
6. `live_tenant_verified=false`をUIとManifestに明示する

## 認証の既定値

- ローカルUAT用Composeは`ATL_AUTH_MODE=disabled`を既定とし、gatewayは`127.0.0.1`だけにbindします。
- この既定値は単一ホスト上の隔離Lab専用です。LAN、共有host、Internetへ公開してはなりません。
- 共有環境へ移す場合は`ATL_AUTH_MODE=api-key`を有効化し、Secret管理、TLS、利用者認証を別Gateで検証します。

## 将来、本番接続を追加する場合の別Gate

- LabとProductionのSecret Store分離
- Egress Default Denyと明示Allowlist
- Keycloak SSO／MFA
- OpenBao短期Credential Lease
- 全mutationへのPermit必須化
- 最小Scopeレビュー
- Security Review、Change Approval、Kill switch、Rollback
- 実テナント照合は任意のS5評価として記録

S4の完了条件に本番／Sandboxの読み取り接続は含めません。

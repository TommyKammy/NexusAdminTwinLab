# Microcks統合

## 位置付け

MicrocksはContract & Simulation Planeです。OpenAPI、AsyncAPI、GraphQL契約の
登録、Baseline Mock、Webhook／Callback、Contract Testを担当します。
Canonical State、Cross-SaaS状態遷移、Scenario、EvidenceはAdmin Twin Kernelが
保持し、Microcks固有の状態へ依存させません。

## 起動

```bash
docker compose -f compose.yaml -f compose.microcks.yaml up -d microcks
```

既定ではMicrocks Uber 1.14.0を`http://localhost:8585`で公開します。
Uber構成は短命なPoC／CI向けです。共有ラボではRegular Distribution、外部認証、
永続Store、Backup、Patch手順を別途Gateで承認してください。

## Contract Import

```bash
sh scripts/microcks_import.sh
```

CLIはコンテナ内からホストのMicrocksへ接続するため、既定URLを
`http://host.docker.internal:8585/api/`としています。Linuxではスクリプトが
`host-gateway`を追加します。別ホストへ接続する場合は次のように上書きします。

```bash
MICROCKS_URL=https://microcks.lab.example.test/api/ \
MICROCKS_CLIENT_ID=... \
MICROCKS_CLIENT_SECRET=... \
sh scripts/microcks_import.sh
```

Import対象：

- `contracts/okta-twin.openapi.yaml`
- `contracts/freshservice-twin.openapi.yaml`
- `contracts/license-events.asyncapi.yaml`
- `contracts/cato-twin.graphql`

## Contract Test

Microcks CLIの`test`を利用し、Admin Twin Labの実Endpointに対するSchema適合を
確認します。API Name／VersionはImport後のMicrocks Service表示に合わせて固定し、
CIでは明示的なRunnerとTimeoutを指定してください。

## 本成果物で実証済みの範囲

- OpenAPI／AsyncAPI／GraphQL契約ファイルの静的検証
- Admin Twin Kernelの実Endpointに対する独自Contract Test
- Importスクリプトの引数、Mount、接続先設計

## 未実証の範囲

本成果物を生成した実行環境にはDocker／Podmanがないため、Microcksコンテナの
起動、Artifact Import、Microcks自身によるContract Testは未実行です。
Docker利用可能環境で`compose.microcks.yaml`を起動し、G0AのPoCを完了してください。

## 設計上の制約

- MicrocksをCross-SaaS Canonical Stateとして使用しません。
- Stateful Mockは単一API内の軽量状態に限定します。
- Contractの正本はGit上のOpenAPI／AsyncAPI／GraphQLです。
- Microcks撤退時にもProvider Adapter、Scenario、Evidenceを維持できる構造です。

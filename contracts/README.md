# Public-Spec Contract Plane

このディレクトリは、実テナントへ接続せず構築する互換SurfaceのGit正本です。

## 主な資産

- `source-register.yaml`：公式公開出典、Capability、実装Route
- `runtime-public-spec.openapi.yaml`：FastAPI Runtime全体から出力したOpenAPI
- `okta-twin.openapi.yaml`：Okta compatibility subset
- `freshservice-twin.openapi.yaml`：Freshservice compatibility subset
- `microsoft-graph-twin.openapi.yaml`：Microsoft Graph／Purview subset
- `lab-behavior.openapi.yaml`：Scenario、Webhook、Fault、Compatibility API
- `cato-twin.graphql`：Cato monitoring GraphQL subset
- `license-events.asyncapi.yaml`：License Capacity Event
- `<provider>/profiles/public-spec-v1.yaml`：Wire／Behavior Profile
- `<provider>/examples/`：Golden Example
- `<provider>/errors/`：Provider Error Example

## 再生成と検証

```bash
PYTHONPATH=src python scripts/export_public_spec_contracts.py
PYTHONPATH=src python scripts/validate_contracts.py
PYTHONPATH=src python scripts/evaluate_s4.py
```

Provider別OpenAPIはRuntime実装から再生成し、Source Registerで公開仕様との根拠を
管理します。Microcksは任意のContract／Mock Planeであり、Canonical State Ownerではありません。

# 運用Runbook

## Local Start

```bash
cp .env.example .env
python -m pip install -e '.[dev,browser]'
alembic upgrade head
python -m nexus_admin_twin_lab seed license-normal --force
python -m nexus_admin_twin_lab serve --host 127.0.0.1 --port 8080
```

## Compose Start

```bash
docker compose up --build -d
docker compose ps
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/readyz
```

## Scenario Operation

```bash
python -m nexus_admin_twin_lab seed license-critical --force
python -m nexus_admin_twin_lab run-sentinel
```

Scenario適用はSynthetic Stateをリセットします。共有ラボでは利用者へ通知してから実行します。

## Evidence Verification

```bash
python -m nexus_admin_twin_lab verify-evidence data/evidence/<run-id>
```

不一致時は、そのEvidenceを受入根拠に使用しません。

## Backup

MVP：

- PostgreSQL volumeまたはSQLite DB
- `data/evidence/`
- `scenarios/`
- `contracts/`
- Git revision

共有ラボでは日次Backupと、月1回のRestore Drillを実施します。

## Reset

```bash
python -m nexus_admin_twin_lab seed license-normal --force
```

## Incident

1. Production hostnameへの通信試行がないか確認
2. 現在ScenarioとFaultを記録
3. Workflow Run IDとEvidenceを保全
4. Mutation系を停止
5. DB／Evidenceの整合性を確認
6. 原因修正後に同一Seedで再現

## Product Admin Surfaces

```text
/okta-admin
/freshservice
/m365-admin
/entra-admin
/intune-admin
/purview
/cato
```

各Surfaceの上部にPublic-Spec Modeと`LIVE TENANT: NO`を表示します。

## S4 Corpus Check

```bash
PYTHONPATH=src python scripts/export_public_spec_contracts.py
PYTHONPATH=src python scripts/validate_contracts.py
PYTHONPATH=src python scripts/evaluate_s4.py
```

`source-register.yaml`の出典、Profile、Golden Example、Known Gap、Runtime Routeの
いずれかが欠けた場合は受入根拠に使用しません。

## Colima UAT Start

```bash
cp .env.colima.example .env.colima
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima up --build -d
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima ps
```

UAT URLは`http://127.0.0.1:8080/ui`です。`.env.colima`はGit管理およびRelease ZIPから除外します。

## Microcks Contract Gate

```bash
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima \
  -f compose.yaml -f compose.microcks.yaml up -d microcks microcks-gateway
sh scripts/microcks_import.sh
sh scripts/microcks_contract_test.sh
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima \
  -f compose.yaml -f compose.microcks.yaml stop microcks microcks-gateway
```

Microcksはvalidation-onlyです。通常UATでは停止します。

## PostgreSQL Backup / Restore Drill

```bash
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima exec -T postgres \
  pg_dump -U admin_twin -d admin_twin_lab -Fc > admin_twin_lab.dump
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima exec -T postgres \
  createdb -U admin_twin admin_twin_lab_restore
docker --context colima-nexus-admin-twin-lab compose --env-file .env.colima exec -T postgres \
  pg_restore -U admin_twin -d admin_twin_lab_restore --clean --if-exists < admin_twin_lab.dump
```

実行前に`.env.colima`のDB user名を確認し、restore先は必ず専用test DB名にします。Volumeを削除する`down -v`はRecovery Drillで使用しません。

## Security Recheck

```bash
python scripts/secret_scan.py --output artifacts/security-results/secret-scan.json
pip-audit
python scripts/generate_sbom.py --output artifacts/sbom.cdx.json
```

`RA-2026-08-02-01`は修正版Python 3.13 image公開時に失効します。Base image更新後はapp／publisherを再buildし、Grype、pytest、container browser gateを再実行します。

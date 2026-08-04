# 開発ガイド

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,browser,postgres,nats,valkey]'
python -m playwright install chromium
```

## Quality Loop

```bash
python -m compileall -q src tests scripts
python scripts/validate_contracts.py
python scripts/validate_scenarios.py
pytest --cov=nexus_admin_twin_lab --cov-report=term-missing
```

## Database Change

```bash
ATL_DATABASE_URL=sqlite:///./data/dev.db alembic revision --autogenerate -m 'change description'
alembic upgrade head
```

Migrationは必ずupgrade／downgrade／upgradeで検査します。

## New Scenario

1. `scenarios/<name>.yaml`を追加
2. `metadata.tags`に`mvp`または対象Phaseを設定
3. `expected`を記述
4. `python scripts/validate_scenarios.py`
5. `python -m nexus_admin_twin_lab evaluate --all`

## Public-Spec Contract Change

1. 公式公開資料を確認し、`contracts/source-register.yaml`へ出典とCapabilityを追加
2. Golden Example／Error／Profile／Known Gapを更新
3. Runtime実装を変更
4. Provider OpenAPIを再生成
5. S4とChromium試験を実行

```bash
PYTHONPATH=src python scripts/export_public_spec_contracts.py
PYTHONPATH=src python scripts/validate_contracts.py
PYTHONPATH=src python scripts/evaluate_s4.py
PYTHONPATH=src python scripts/capture_admin_surfaces.py
```

実テナントResponseを取得できなくても、この手順だけでS4 Gateを完了できます。

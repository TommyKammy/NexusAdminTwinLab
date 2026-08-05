#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"

mkdir -p artifacts/validation artifacts/evaluation artifacts/performance artifacts/test-run

python -m compileall -q src tests migrations scripts
printf 'COMPILEALL: PASS\n' | tee artifacts/validation/compileall.txt
python scripts/export_public_spec_contracts.py \
  2>&1 | tee artifacts/validation/contract-export.txt
python scripts/validate_contracts.py \
  2>&1 | tee artifacts/validation/contract-validation.txt
python scripts/validate_scenarios.py \
  2>&1 | tee artifacts/validation/scenario-validation.txt
python scripts/validate_deployment.py \
  2>&1 | tee artifacts/validation/deployment-validation.txt
python scripts/check_no_production_secrets.py \
  2>&1 | tee artifacts/validation/secret-check.txt
python scripts/check_project_dependencies.py \
  --extras dev,browser,nats,valkey \
  --output artifacts/dependency-inventory.json \
  2>&1 | tee artifacts/validation/dependency-check.txt
python scripts/generate_sbom.py \
  --extras dev,browser,postgres,nats,valkey,security \
  --output artifacts/sbom.cdx.json \
  2>&1 | tee artifacts/validation/sbom-generation.txt

python -m nexus_admin_twin_lab init-db \
  2>&1 | tee artifacts/validation/database-migration.txt
python -m nexus_admin_twin_lab evaluate \
  --all \
  --output-dir artifacts/evaluation \
  2>&1 | tee artifacts/evaluation/evaluation-cli.txt

python scripts/evaluate_s4.py \
  --output-dir artifacts/compatibility \
  2>&1 | tee artifacts/validation/s4-runtime-evaluation.txt

python scripts/benchmark_sentinel.py \
  --iterations 5 \
  --max-p95-seconds 5 \
  --output-dir artifacts/performance \
  2>&1 | tee artifacts/validation/performance-smoke.txt

rm -f .coverage .coverage.*

python -m coverage run --parallel-mode --branch --source=nexus_admin_twin_lab \
  -m pytest -p no:ddtrace -vv \
  tests/test_api.py tests/test_capacity.py tests/test_cli.py tests/test_contracts.py \
  tests/test_dependency_inventory.py tests/test_deployment.py tests/test_migrations.py \
  tests/test_public_spec_s4.py \
  --junitxml=artifacts/test-run/core-junit.xml \
  > artifacts/test-run/core-pytest.txt 2>&1
cat artifacts/test-run/core-pytest.txt

python -m coverage run --parallel-mode --branch --source=nexus_admin_twin_lab \
  -m pytest -p no:ddtrace -vv \
  tests/test_scenarios.py tests/test_security.py tests/test_server_startup.py \
  tests/test_outbox_publisher.py tests/test_workflow_lock.py \
  --junitxml=artifacts/test-run/workflow-junit.xml

python -m coverage combine
python -m coverage report --fail-under=80 \
  > artifacts/test-run/coverage-report.txt
cat artifacts/test-run/coverage-report.txt
python -m coverage json -o artifacts/test-run/coverage.json
python -m coverage xml -o artifacts/test-run/coverage.xml

python -m pytest -p no:ddtrace -m browser -vv \
  --junitxml=artifacts/test-run/browser-junit.xml

python scripts/capture_portal.py \
  --output artifacts/admin-twin-lab-ui.png \
  --scenario license-critical \
  2>&1 | tee artifacts/validation/browser-capture.txt

python scripts/capture_admin_surfaces.py \
  --output-dir artifacts/screenshots \
  --contact-sheet artifacts/admin-surfaces-contact-sheet.png \
  2>&1 | tee artifacts/validation/admin-surface-capture.txt

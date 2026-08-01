.PHONY: install dev test test-browser evaluate capture run reset validate validate-contracts validate-scenarios validate-deployment validate-dependencies migrate migration-test compose-config package

install:
	python -m pip install -e '.[dev,browser]'

dev:
	ATL_AUTH_MODE=disabled uvicorn nexus_admin_twin_lab.app:create_app --factory --reload --host 0.0.0.0 --port 8080

test:
	pytest --cov=nexus_admin_twin_lab --cov-report=term-missing

test-browser:
	pytest -m browser -v

evaluate:
	python -m nexus_admin_twin_lab evaluate --all --output-dir artifacts/evaluation

capture:
	python scripts/capture_portal.py --output artifacts/admin-twin-lab-ui.png

run:
	python -m nexus_admin_twin_lab serve --host 0.0.0.0 --port 8080

reset:
	python -m nexus_admin_twin_lab seed license-normal --force

validate: validate-contracts validate-scenarios validate-deployment validate-dependencies
	python scripts/check_no_production_secrets.py
	python -m compileall -q src tests migrations scripts

validate-contracts:
	python scripts/validate_contracts.py

validate-scenarios:
	python scripts/validate_scenarios.py

validate-deployment:
	python scripts/validate_deployment.py

validate-dependencies:
	python scripts/check_project_dependencies.py --extras dev,browser --output artifacts/dependency-inventory.json

migrate:
	alembic upgrade head

migration-test:
	alembic upgrade head
	alembic downgrade base
	alembic upgrade head

compose-config:
	docker compose config >/dev/null

package:
	python scripts/package_release.py

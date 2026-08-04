#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
DOCKER_CONTEXT="${DOCKER_CONTEXT:-colima-nexus-admin-twin-lab}"
MICROCKS_URL="${MICROCKS_URL:-http://host.docker.internal:8585/api/}"
MICROCKS_HOST_API="${MICROCKS_HOST_API:-http://127.0.0.1:8585/api}"
CLI_IMAGE="${MICROCKS_CLI_IMAGE:-quay.io/microcks/microcks-cli:1.0.2@sha256:7c0ea4c73f68e17614512499d5d707b52fa6d2539375778efa760c10cf25aa2e}"
SERVICE="${MICROCKS_TEST_SERVICE:-Nexus Admin Twin Lab Colima Adapter:0.5.0}"
TEST_ENDPOINT="${MICROCKS_TEST_ENDPOINT:-http://app:8080}"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/artifacts/microcks-contract-results}"

mkdir -p "$OUT_DIR"

set +e
env -u DOCKER_HOST docker --context "$DOCKER_CONTEXT" run --rm \
  --add-host host.docker.internal:host-gateway \
  "$CLI_IMAGE" microcks test \
  "$SERVICE" "$TEST_ENDPOINT" OPEN_API_SCHEMA \
  --microcksURL="$MICROCKS_URL" \
  --keycloakClientId="${MICROCKS_CLIENT_ID:-unused}" \
  --keycloakClientSecret="${MICROCKS_CLIENT_SECRET:-unused}" \
  --waitFor="${MICROCKS_WAIT_FOR:-30sec}" \
  2>&1 | tee "$OUT_DIR/cli.log"
CLI_RC=$?
set -e

TEST_ID=$(sed -n 's/.*test "\([^"]*\)".*/\1/p' "$OUT_DIR/cli.log" | tail -1)
if [ -z "$TEST_ID" ]; then
  echo "Microcks test id was not returned" >&2
  exit "${CLI_RC:-1}"
fi

curl -fsS "$MICROCKS_HOST_API/tests/$TEST_ID" > "$OUT_DIR/test-result.json"
python3 - "$OUT_DIR/test-result.json" "$OUT_DIR/TEST_RESULT.md" <<'PY'
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
target = Path(sys.argv[2])
result = json.loads(source.read_text(encoding="utf-8"))
cases = result.get("testCaseResults", [])
steps = sum(len(case.get("testStepResults", [])) for case in cases)
passed = sum(1 for case in cases if case.get("success"))
status = "PASS" if result.get("success") else "FAIL"
target.write_text(
    "\n".join(
        [
            "# Microcks Contract Test",
            "",
            f"Status: {status}",
            "",
            f"- Test ID: `{result.get('id')}`",
            f"- Service ID: `{result.get('serviceId')}`",
            f"- Endpoint: `{result.get('testedEndpoint')}`",
            f"- Runner: `{result.get('runnerType')}`",
            f"- Cases passed: {passed}/{len(cases)}",
            f"- Executed steps: {steps}",
            f"- Elapsed milliseconds: {result.get('elapsedTime')}",
            "",
        ]
    ),
    encoding="utf-8",
)
print(f"MICROCKS CONTRACT TEST: {status} cases={passed}/{len(cases)} steps={steps}")
raise SystemExit(0 if result.get("success") else 1)
PY

test "$CLI_RC" -eq 0

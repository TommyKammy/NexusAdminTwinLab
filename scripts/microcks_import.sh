#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
MICROCKS_URL="${MICROCKS_URL:-http://host.docker.internal:8585/api/}"
CLI_IMAGE="${MICROCKS_CLI_IMAGE:-quay.io/microcks/microcks-cli:latest}"
ARTIFACTS='/work/contracts/okta-twin.openapi.yaml:true,/work/contracts/freshservice-twin.openapi.yaml:true,/work/contracts/license-events.asyncapi.yaml:true,/work/contracts/cato-twin.graphql:true'

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is required to run the Microcks CLI container" >&2
  exit 127
fi

docker run --rm \
  --add-host host.docker.internal:host-gateway \
  -v "$ROOT_DIR/contracts:/work/contracts:ro" \
  "$CLI_IMAGE" microcks import \
  "$ARTIFACTS" \
  --microcksURL="$MICROCKS_URL" \
  --keycloakClientId="${MICROCKS_CLIENT_ID:-unused}" \
  --keycloakClientSecret="${MICROCKS_CLIENT_SECRET:-unused}"

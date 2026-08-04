#!/usr/bin/env sh
set -eu
URL="${MICROCKS_URL:-http://localhost:8585}"
echo "Checking Microcks at $URL"
curl --fail --silent --show-error "$URL/api/services" >/dev/null
echo "Microcks API reachable. Import contracts with microcks-cli or the Microcks UI."

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_FILE="${SCRIPT_DIR}/universal_login.html"
PYTHON_BIN="${PYTHON_BIN:-${SCRIPT_DIR}/.venv/bin/python}"
if [[ ! -x "$PYTHON_BIN" ]] && [[ "$PYTHON_BIN" == "${SCRIPT_DIR}/.venv/bin/python" ]]; then
  PYTHON_BIN=python3
fi

: "${AUTH0_DOMAIN:?Set AUTH0_DOMAIN}"
: "${AUTH0_MANAGEMENT_TOKEN:?Set AUTH0_MANAGEMENT_TOKEN}"

echo "Building Universal Login template from branding.yaml..."
"$PYTHON_BIN" "${SCRIPT_DIR}/build_template.py"

if [[ ! -f "$TEMPLATE_FILE" ]]; then
  echo "Template not found: $TEMPLATE_FILE" >&2
  exit 1
fi

RESPONSE_FILE="$(mktemp)"
trap 'rm -f "$RESPONSE_FILE"' EXIT

echo "Deployment started: uploading Universal Login template to ${AUTH0_DOMAIN}"

CURL_STATUS=0
HTTP_CODE="$(curl --silent --show-error \
  --request PUT \
  --url "https://${AUTH0_DOMAIN}/api/v2/branding/templates/universal-login" \
  --header "Authorization: Bearer ${AUTH0_MANAGEMENT_TOKEN}" \
  --header "Content-Type: text/html" \
  --data-binary "@${TEMPLATE_FILE}" \
  --output "$RESPONSE_FILE" \
  --write-out '%{http_code}')" || CURL_STATUS=$?

if [[ "$CURL_STATUS" -ne 0 ]]; then
  echo "Deployment failed: curl exit code ${CURL_STATUS}, HTTP ${HTTP_CODE:-000} (000 means no HTTP response)." >&2
  exit "$CURL_STATUS"
fi

if [[ "$HTTP_CODE" == 2[0-9][0-9] ]]; then
  echo "Deployment completed successfully (HTTP ${HTTP_CODE})."
else
  echo "Deployment failed (HTTP ${HTTP_CODE})." >&2
  if [[ -s "$RESPONSE_FILE" ]]; then
    cat "$RESPONSE_FILE" >&2
    echo >&2
  fi
  exit 1
fi

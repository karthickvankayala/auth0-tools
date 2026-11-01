#!/usr/bin/env bash
# Fetch an application access token using the client credentials flow.
set -euo pipefail
set +x

usage() {
  cat <<'EOF'
Usage: get-client-token.sh [--access-token]

Required exported variables:
  AUTH0_CLIENT_ID      Machine-to-machine application's client ID
  AUTH0_CLIENT_SECRET Application's client secret

Optional exported variables:
  AUTH0_DOMAIN        Default: boardroomlimited.au.auth0.com
  AUTH0_TENANT_DOMAIN Canonical tenant hostname for the Management API audience
                      Required with a custom AUTH0_DOMAIN unless AUTH0_AUDIENCE
                      is set. Otherwise defaults to AUTH0_DOMAIN.
  AUTH0_AUDIENCE      Default: https://<AUTH0_TENANT_DOMAIN>/api/v2/
                      May also be set to your target API's identifier.
  AUTH0_SCOPE         Optional space-separated API permissions

Run these commands in your terminal:
  export AUTH0_CLIENT_ID='your-client-id'
  export AUTH0_CLIENT_SECRET='your-client-secret'
  ./get-client-token.sh

Using this tenant's custom domain:
  export AUTH0_DOMAIN='auth.dev.employeeserve.com.au'
  export AUTH0_TENANT_DOMAIN='boardroomlimited.au.auth0.com'
  ./get-client-token.sh
Use the same AUTH0_DOMAIN when calling the Management API with this token.

Fetch and export the token for create-enrollment-ticket.sh:
  AUTH0_MANAGEMENT_TOKEN=$(./get-client-token.sh --access-token) &&
    export AUTH0_MANAGEMENT_TOKEN
  ./auth0-tools/create-enrollment-ticket.sh

By default, prints the full JSON response (access_token, token_type, etc.).
--access-token parses the response and prints only access_token (requires python3).
A child script cannot export variables into its parent shell; use the assignment
above to set the variable in your current terminal. Do not source this script.
The application must be authorized for the target API and requested permissions.
This flow authenticates the application and does not require a browser/code.
EOF
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then usage; exit 0; fi
token_only=false
if [[ $# -eq 1 && "$1" == '--access-token' ]]; then
  token_only=true
elif [[ $# -ne 0 ]]; then
  fail 'Expected --access-token or no arguments. Use --help.'
fi
command -v curl >/dev/null 2>&1 || fail 'curl is required.'
if [[ "$token_only" == true ]]; then
  command -v python3 >/dev/null 2>&1 || fail 'python3 is required for --access-token.'
fi
[[ -n "${AUTH0_CLIENT_ID:-}" ]] || fail 'Export AUTH0_CLIENT_ID.'
[[ -n "${AUTH0_CLIENT_SECRET:-}" ]] || fail 'Export AUTH0_CLIENT_SECRET.'

domain="${AUTH0_DOMAIN:-boardroomlimited.au.auth0.com}"
domain="${domain#https://}"
domain="${domain%/}"
[[ "$domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*(:[0-9]+)?$ ]] || fail 'AUTH0_DOMAIN must be a hostname, optionally prefixed with https://.'
tenant_domain="${AUTH0_TENANT_DOMAIN:-}"
if [[ -n "$tenant_domain" ]]; then
  tenant_domain="${tenant_domain#https://}"
  tenant_domain="${tenant_domain%/}"
  [[ "$tenant_domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'AUTH0_TENANT_DOMAIN must be a hostname.'
fi
if [[ -z "${AUTH0_AUDIENCE:-}" && -z "$tenant_domain" ]]; then
  case "$domain" in
    *.auth0.com) tenant_domain="$domain" ;;
    *) fail 'For a custom AUTH0_DOMAIN, export AUTH0_TENANT_DOMAIN (canonical tenant hostname) or AUTH0_AUDIENCE (exact API identifier). The Management API audience cannot use the custom domain.' ;;
  esac
fi
audience="${AUTH0_AUDIENCE:-https://${tenant_domain}/api/v2/}"

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-client-token.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
# Keep credentials out of curl's command-line arguments.
printf '%s' "$AUTH0_CLIENT_ID" > "$request_dir/client-id"
printf '%s' "$AUTH0_CLIENT_SECRET" > "$request_dir/secret"
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "https://${domain}/oauth/token"
  --header 'Content-Type: application/x-www-form-urlencoded'
  --data-urlencode 'grant_type=client_credentials'
  --data-urlencode "client_id@${request_dir}/client-id"
  --data-urlencode "client_secret@${request_dir}/secret"
  --data-urlencode "audience=${audience}"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if [[ -n "${AUTH0_SCOPE:-}" ]]; then args+=(--data-urlencode "scope=${AUTH0_SCOPE}"); fi
if ! status=$(curl "${args[@]}"); then fail 'Token request failed before receiving a complete response.'; fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Auth0 client token request failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  if [[ "$status" == 401 || "$status" == 403 ]]; then
    printf 'Requested audience: %s\nFor the Management API, use the canonical tenant audience even when AUTH0_DOMAIN is a custom domain.\n' "$audience" >&2
    printf 'Check client credentials, client_secret_post authentication, client_credentials grant, and target API authorization.\n' >&2
  fi
  exit 1
fi
if [[ "$token_only" == true ]]; then
  python3 - "$request_dir/response" <<'PY'
import json
import sys

try:
    with open(sys.argv[1]) as response:
        payload = json.load(response)
    token = payload.get('access_token') if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token.strip() or any(c.isspace() for c in token):
        raise ValueError('Response is missing a valid access_token.')
except (OSError, ValueError) as error:
    print(f'Error: Could not read access_token: {error}', file=sys.stderr)
    sys.exit(1)
print(token)
PY
else
  cat "$request_dir/response"
  printf '\n'
fi

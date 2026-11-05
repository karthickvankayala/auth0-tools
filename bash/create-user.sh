#!/usr/bin/env bash
# Create an Auth0 database or passwordless user through the Management API.
set -euo pipefail
set +x

usage() {
  cat <<'EOF'
Usage: create-user.sh [EMAIL]

Creates a user with POST /api/v2/users and prints the JSON response.
Requires curl and python3. --help makes no request.

Required exported variables:
  AUTH0_MANAGEMENT_TOKEN  Management API token with create:users permission
  AUTH0_CONNECTION        Connection NAME, not connection ID

Profile variables (requirements depend on the connection):
  AUTH0_EMAIL             Email address (argument overrides)
  AUTH0_USERNAME          Username, if enabled/required by the connection
  AUTH0_PHONE_NUMBER      Phone number for an SMS passwordless connection

Optional exported variables:
  AUTH0_DOMAIN            Default: boardroomlimited.au.auth0.com
  AUTH0_CUSTOM_DOMAIN     Optional auth0-custom-domain header
  AUTH0_USER_ID           Custom user ID
  AUTH0_NAME, AUTH0_GIVEN_NAME, AUTH0_FAMILY_NAME, AUTH0_NICKNAME, AUTH0_PICTURE
  AUTH0_EMAIL_VERIFIED, AUTH0_PHONE_VERIFIED, AUTH0_VERIFY_EMAIL, AUTH0_BLOCKED
                          Each must be true or false; omitted fields use API defaults
  AUTH0_APP_METADATA      JSON object, e.g. '{"issuer_id":"abcd"}'
  AUTH0_USER_METADATA     JSON object

Example (from this folder):
  export AUTH0_MANAGEMENT_TOKEN='your-management-api-token'
  export AUTH0_CONNECTION='Username-Password-Authentication'
  export AUTH0_APP_METADATA='{"issuer_id":"abcd"}'
  ./create-user.sh 'user@example.com'

The M2M application must be enabled for the selected connection (enabled_clients).
Use the same domain that issued the Management API token. Bearer headers and
request bodies are sent through private temporary files without logging them.
Creating a user does not automatically assign organization membership.
Reference: https://auth0.com/docs/api/management/v2/users/post-users
EOF
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then usage; exit 0; fi
[[ $# -le 1 ]] || fail 'Expected at most one email address. Use --help.'
for dependency in curl python3; do
  command -v "$dependency" >/dev/null 2>&1 || fail "$dependency is required."
done
[[ -n "${AUTH0_MANAGEMENT_TOKEN:-}" ]] || fail 'Export AUTH0_MANAGEMENT_TOKEN with create:users permission.'
domain="${AUTH0_DOMAIN:-boardroomlimited.au.auth0.com}"
domain="${domain#https://}"
domain="${domain%/}"
[[ "$domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*(:[0-9]+)?$ ]] || fail 'AUTH0_DOMAIN must be a hostname, optionally prefixed with https://.'
custom_domain="${AUTH0_CUSTOM_DOMAIN:-}"
[[ -z "$custom_domain" || "$custom_domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'AUTH0_CUSTOM_DOMAIN must be a hostname.'
export AUTH0_EMAIL="${1:-${AUTH0_EMAIL:-}}"
token="$AUTH0_MANAGEMENT_TOKEN"
[[ "$token" != *$'\r'* && "$token" != *$'\n'* ]] || fail 'Token must be a single line.'

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-create-user.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
printf 'Authorization: Bearer %s\n' "$token" > "$request_dir/headers"
python3 - <<'PAYLOAD' > "$request_dir/payload"
import json
import os
import sys

def fail(message):
    print('Error: ' + message, file=sys.stderr)
    sys.exit(1)

payload = {}
for field in ('connection', 'email', 'username', 'phone_number',
              'user_id', 'name', 'given_name', 'family_name', 'nickname', 'picture'):
    value = os.environ.get('AUTH0_' + field.upper())
    if value:
        payload[field] = value
if not payload.get('connection'):
    fail('Export AUTH0_CONNECTION (connection name).')
for field in ('email_verified', 'phone_verified', 'verify_email', 'blocked'):
    variable = 'AUTH0_' + field.upper()
    value = os.environ.get(variable)
    if value is not None:
        if value not in ('true', 'false'):
            fail(variable + ' must be true or false.')
        payload[field] = value == 'true'
for field in ('app_metadata', 'user_metadata'):
    variable = 'AUTH0_' + field.upper()
    value = os.environ.get(variable)
    if value is not None:
        try:
            metadata = json.loads(value)
        except ValueError:
            fail(variable + ' must be a valid JSON object.')
        if not isinstance(metadata, dict):
            fail(variable + ' must be a JSON object.')
        payload[field] = metadata
print(json.dumps(payload))
PAYLOAD
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "https://${domain}/api/v2/users"
  --header "@${request_dir}/headers"
  --header 'Content-Type: application/json'
  --data-binary "@${request_dir}/payload"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if [[ -n "$custom_domain" ]]; then args+=(--header "auth0-custom-domain: ${custom_domain}"); fi
if ! status=$(curl "${args[@]}"); then fail 'Create user request failed before receiving a complete response.'; fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Auth0 create user request failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  exit 1
fi
cat "$request_dir/response"
printf '\n'

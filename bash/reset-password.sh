#!/usr/bin/env bash
# Send a password reset email for an Auth0 database connection.
set -euo pipefail
set +x

usage() {
  cat <<'EOF'
Usage: reset-password.sh [EMAIL]

Sends a password reset email using POST /dbconnections/change_password.
Requires curl and python3. No request is made by --help.

Required exported variables:
  AUTH0_CLIENT_ID       Application client ID with the connection enabled
  AUTH0_CONNECTION      Database connection name (not its ID)
  AUTH0_EMAIL           Recipient email (argument overrides)

Optional exported variables:
  AUTH0_DOMAIN          Default: boardroomlimited.au.auth0.com
                        Set to your custom domain to use it for the request
  AUTH0_ORGANIZATION_ID  Organization ID for organization-specific email context

Example (from this folder):
  export AUTH0_CLIENT_ID='your-client-id'
  export AUTH0_CONNECTION='Username-Password-Authentication'
  ./reset-password.sh 'user@example.com'

No client secret or Management API token is required. Only database connections
are supported. The user chooses a new password through the emailed reset link.
The Auth0 response is printed to stdout; errors go to stderr. A successful
response does not confirm that the account exists or the email was delivered.

Reference: https://auth0.com/docs/api/authentication#change-password
EOF
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then usage; exit 0; fi
[[ $# -le 1 ]] || fail 'Expected at most one email address. Use --help.'
for dependency in curl python3; do
  command -v "$dependency" >/dev/null 2>&1 || fail "$dependency is required."
done
[[ -n "${AUTH0_CLIENT_ID:-}" ]] || fail 'Export AUTH0_CLIENT_ID.'
[[ -n "${AUTH0_CONNECTION:-}" ]] || fail 'Export AUTH0_CONNECTION (database connection name).'
export AUTH0_EMAIL="${1:-${AUTH0_EMAIL:-}}"
[[ -n "$AUTH0_EMAIL" ]] || fail 'Supply an email argument or export AUTH0_EMAIL.'

domain="${AUTH0_DOMAIN:-boardroomlimited.au.auth0.com}"
domain="${domain#https://}"
domain="${domain%/}"
[[ "$domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*(:[0-9]+)?$ ]] || fail 'AUTH0_DOMAIN must be a hostname, optionally prefixed with https://.'

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-password-reset.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
# Encode values as JSON and keep the recipient out of curl's command line.
python3 - <<'PY' > "$request_dir/payload"
import json
import os

payload = {
    'client_id': os.environ['AUTH0_CLIENT_ID'],
    'email': os.environ['AUTH0_EMAIL'],
    'connection': os.environ['AUTH0_CONNECTION'],
}
if os.environ.get('AUTH0_ORGANIZATION_ID'):
    payload['organization'] = os.environ['AUTH0_ORGANIZATION_ID']
print(json.dumps(payload))
PY
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "https://${domain}/dbconnections/change_password"
  --header 'Content-Type: application/json'
  --data-binary "@${request_dir}/payload"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if ! status=$(curl "${args[@]}"); then
  fail 'Password reset request failed before receiving a complete response.'
fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Auth0 password reset request failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  exit 1
fi
cat "$request_dir/response"
printf '\n'

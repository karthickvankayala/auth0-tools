#!/usr/bin/env bash
# Create a password reset URL using the Auth0 Management API.
set -euo pipefail
set +x

usage() {
  cat <<'EOF'
Usage: create-password-change-ticket.sh [USER_ID]

Creates a password change ticket and prints the JSON response containing its URL.
This endpoint creates a link; it does not send a password reset email.
Requires curl and python3. --help does not make a request.

Required exported variables:
  AUTH0_MANAGEMENT_TOKEN       Management API token with create:user_tickets

Choose one user identification method:
  AUTH0_USER_ID                User ID (positional argument overrides)
  AUTH0_CONNECTION_ID          Database connection ID, paired with AUTH0_EMAIL
  AUTH0_EMAIL                  Email; cannot be combined with a user ID

Optional exported variables:
  AUTH0_DOMAIN                 Default: boardroomlimited.au.auth0.com
  AUTH0_CUSTOM_DOMAIN          Optional auth0-custom-domain header (no default)
  AUTH0_CLIENT_ID              Application ID; used for New Universal Login
                              application details and default login route
  AUTH0_ISSUER                 Append issuer to the returned ticket URL for
                              EmployeeServe/InvestorServe return-link context
  AUTH0_ORGANIZATION_ID        Organization context; incompatible with result URL
  AUTH0_RESULT_URL             Classic Universal Login redirect URL
                              With client ID, requires a custom password reset
                              page and Password Reset Post Challenge Action
  AUTH0_TTL_SEC                Nonnegative integer; omitted or 0 means 5 days
  AUTH0_MARK_EMAIL_AS_VERIFIED true or false; omitted means Auth0 default (false)
  AUTH0_INCLUDE_EMAIL_IN_REDIRECT
                              true or false; omitted means Auth0 default

Examples (from this folder):
  export AUTH0_MANAGEMENT_TOKEN='your-management-api-token'
  ./create-password-change-ticket.sh 'auth0|123456'

  export AUTH0_CONNECTION_ID='con_0000000000000001'
  export AUTH0_EMAIL='user@example.com'
  ./create-password-change-ticket.sh

The returned URL grants access to the password reset flow. Deliver it only to
an appropriately verified user.
Reference: https://auth0.com/docs/api/management/v2/tickets/post-password-change
EOF
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then usage; exit 0; fi
[[ $# -le 1 ]] || fail 'Expected at most one user ID. Use --help.'
for dependency in curl python3; do
  command -v "$dependency" >/dev/null 2>&1 || fail "$dependency is required."
done
[[ -n "${AUTH0_MANAGEMENT_TOKEN:-}" ]] || fail 'Export AUTH0_MANAGEMENT_TOKEN with create:user_tickets permission.'
domain="${AUTH0_DOMAIN:-boardroomlimited.au.auth0.com}"
domain="${domain#https://}"
domain="${domain%/}"
[[ "$domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*(:[0-9]+)?$ ]] || fail 'AUTH0_DOMAIN must be a hostname, optionally prefixed with https://.'
custom_domain="${AUTH0_CUSTOM_DOMAIN:-}"
[[ -z "$custom_domain" || "$custom_domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'AUTH0_CUSTOM_DOMAIN must be a hostname.'
export AUTH0_USER_ID="${1:-${AUTH0_USER_ID:-}}"
token="$AUTH0_MANAGEMENT_TOKEN"
[[ "$token" != *$'\r'* && "$token" != *$'\n'* ]] || fail 'Token must be a single line.'

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-password-ticket.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
printf 'Authorization: Bearer %s\n' "$token" > "$request_dir/headers"
python3 - <<'PAYLOAD' > "$request_dir/payload"
import json
import os
import re
import sys

def fail(message):
    print('Error: ' + message, file=sys.stderr)
    sys.exit(1)

payload = {}
for field in ('user_id', 'connection_id', 'email', 'client_id', 'organization_id', 'result_url'):
    value = os.environ.get('AUTH0_' + field.upper())
    if value:
        payload[field] = value
if 'user_id' in payload:
    if 'connection_id' in payload or 'email' in payload:
        fail('Use a user ID OR connection ID and email, not both.')
elif not ('connection_id' in payload and 'email' in payload):
    fail('Supply a user ID or both AUTH0_CONNECTION_ID and AUTH0_EMAIL.')
if 'organization_id' in payload and 'result_url' in payload:
    fail('AUTH0_RESULT_URL cannot be combined with AUTH0_ORGANIZATION_ID.')
value = os.environ.get('AUTH0_TTL_SEC')
if value is not None:
    if not re.fullmatch(r'[0-9]+', value):
        fail('AUTH0_TTL_SEC must be a nonnegative integer.')
    payload['ttl_sec'] = int(value)
for variable, field in (
    ('AUTH0_MARK_EMAIL_AS_VERIFIED', 'mark_email_as_verified'),
    ('AUTH0_INCLUDE_EMAIL_IN_REDIRECT', 'includeEmailInRedirect'),
):
    value = os.environ.get(variable)
    if value is not None:
        if value not in ('true', 'false'):
            fail(variable + ' must be true or false.')
        payload[field] = value == 'true'
print(json.dumps(payload))
PAYLOAD
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "https://${domain}/api/v2/tickets/password-change"
  --header "@${request_dir}/headers"
  --header 'Content-Type: application/json'
  --data-binary "@${request_dir}/payload"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if [[ -n "$custom_domain" ]]; then args+=(--header "auth0-custom-domain: ${custom_domain}"); fi
if ! status=$(curl "${args[@]}"); then fail 'Password change ticket request failed before receiving a complete response.'; fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Auth0 password change ticket request failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  exit 1
fi
if [[ -n "${AUTH0_ISSUER:-}" ]]; then
  python3 - "$request_dir/response" <<'PYTHON'
import json
import os
import sys
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

with open(sys.argv[1]) as response_file:
    response = json.load(response_file)
url = urlsplit(response['ticket'])
query = [(key, value) for key, value in parse_qsl(url.query, keep_blank_values=True) if key != 'issuer']
query.append(('issuer', os.environ['AUTH0_ISSUER']))
response['ticket'] = urlunsplit((url.scheme, url.netloc, url.path, urlencode(query), url.fragment))
print(json.dumps(response))
PYTHON
else
  cat "$request_dir/response"
  printf '\n'
fi

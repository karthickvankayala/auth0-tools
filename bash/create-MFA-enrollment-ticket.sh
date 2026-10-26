#!/usr/bin/env bash
set -euo pipefail
set +x

usage() {
  cat <<'EOF'
Usage: create-MFA-enrollment-ticket.sh [USER_ID]

Creates a Guardian MFA enrollment ticket and prints the JSON response.
Prints request headers (Authorization masked) and the JSON body to stderr.
Defaults match the supplied request, including sending an enrollment email.
Requires curl and python3. No request is made by --help.

Environment variables (export these in your terminal):
  AUTH0_MANAGEMENT_TOKEN           Required Management API token
  AUTH0_DOMAIN                     Default: boardroomlimited.au.auth0.com
  AUTH0_CUSTOM_DOMAIN              Default: auth.dev.employeeserve.com.au
                                  Set to empty to omit the custom domain header
  AUTH0_USER_ID                    Default: auth0|2108737 (argument overrides)
  AUTH0_EMAIL                      Default: karthick.vankayala@sekuro.io
                                  Set to empty to use the user's default email
  AUTH0_SEND_MAIL                  true (default) or false
  AUTH0_EMAIL_LOCALE               Default: en
  AUTH0_ALLOW_MULTIPLE_ENROLLMENTS  true (default) or false
  AUTH0_FACTOR                    Default: otp

Example:
  export AUTH0_MANAGEMENT_TOKEN='your-management-api-token'
  ./create-MFA-enrollment-ticket.sh 'auth0|2108737'

Use a Management API token with create:guardian_enrollment_tickets permission.
EOF
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then usage; exit 0; fi
[[ $# -le 1 ]] || fail 'Expected at most one user ID. Use --help.'
for dependency in curl python3; do
  command -v "$dependency" >/dev/null 2>&1 || fail "$dependency is required."
done
[[ -n "${AUTH0_MANAGEMENT_TOKEN:-}" ]] || fail 'AUTH0_MANAGEMENT_TOKEN=$(./get-client-token.sh --access-token) && export AUTH0_MANAGEMENT_TOKEN'

domain="${AUTH0_DOMAIN:-boardroomlimited.au.auth0.com}"
domain="${domain#https://}"
domain="${domain%/}"
[[ "$domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*(:[0-9]+)?$ ]] || fail 'AUTH0_DOMAIN must be a hostname.'
custom_domain="${AUTH0_CUSTOM_DOMAIN-auth.dev.employeeserve.com.au}"
[[ -z "$custom_domain" || "$custom_domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || fail 'AUTH0_CUSTOM_DOMAIN must be a hostname.'
export AUTH0_USER_ID="${1:-${AUTH0_USER_ID:-auth0|2108737}}"
export AUTH0_EMAIL="${AUTH0_EMAIL-karthick.vankayala@sekuro.io}"
export AUTH0_SEND_MAIL="${AUTH0_SEND_MAIL:-true}"
export AUTH0_EMAIL_LOCALE="${AUTH0_EMAIL_LOCALE:-en}"
export AUTH0_ALLOW_MULTIPLE_ENROLLMENTS="${AUTH0_ALLOW_MULTIPLE_ENROLLMENTS:-true}"
export AUTH0_FACTOR="${AUTH0_FACTOR:-otp}"
for boolean in "$AUTH0_SEND_MAIL" "$AUTH0_ALLOW_MULTIPLE_ENROLLMENTS"; do
  [[ "$boolean" == true || "$boolean" == false ]] || fail 'Boolean settings must be true or false.'
done
case "$AUTH0_FACTOR" in
  push-notification|phone|email|otp|webauthn-roaming|webauthn-platform) ;;
  *) fail 'Unsupported AUTH0_FACTOR. Use --help.' ;;
esac

token="${AUTH0_MANAGEMENT_TOKEN:-}"
[[ "$token" != *$'\r'* && "$token" != *$'\n'* ]] || fail 'Token must be a single line.'

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-enrollment.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
# Keep the bearer token out of curl's command-line arguments.
printf 'Authorization: Bearer %s\n' "$token" > "$request_dir/headers"
python3 - <<'PY' > "$request_dir/payload"
import json
import os

payload = {
    'user_id': os.environ['AUTH0_USER_ID'],
    'send_mail': os.environ['AUTH0_SEND_MAIL'] == 'true',
    'email_locale': os.environ['AUTH0_EMAIL_LOCALE'],
    'allow_multiple_enrollments': os.environ['AUTH0_ALLOW_MULTIPLE_ENROLLMENTS'] == 'true',
    'factor': os.environ['AUTH0_FACTOR'],
}
if os.environ['AUTH0_EMAIL']:
    payload['email'] = os.environ['AUTH0_EMAIL']
print(json.dumps(payload, indent=2))
PY
printf 'Request headers:\nAuthorization: Bearer [MASKED]\nContent-Type: application/json\n' >&2
if [[ -n "$custom_domain" ]]; then
  printf 'auth0-custom-domain: %s\n' "$custom_domain" >&2
fi
printf '\nRequest body:\n' >&2
cat "$request_dir/payload" >&2
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "https://${domain}/api/v2/guardian/enrollments/ticket"
  --header "@${request_dir}/headers"
  --header 'Content-Type: application/json'
  --data-binary "@${request_dir}/payload"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if [[ -n "$custom_domain" ]]; then args+=(--header "auth0-custom-domain: ${custom_domain}"); fi
if ! status=$(curl "${args[@]}"); then fail 'Enrollment ticket request failed before receiving a complete response.'; fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Auth0 enrollment ticket request failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  exit 1
fi
cat "$request_dir/response"
printf '\n'

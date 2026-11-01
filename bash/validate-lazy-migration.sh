#!/usr/bin/env bash
# Call EmployeeServe's lazy migration validation endpoint.
set -euo pipefail
set +x

usage() {
  cat <<'EOF'
Usage: validate-lazy-migration.sh [EMAIL]

POSTs to the lazy migration validation endpoint and prints its response.
Sends the required JSON body: {"username": "email", "password": "password"}.
Requires curl and python3. --help does not make a request.

Required exported variables:
  AUTH0_MIGRATION_KEY  Value for the X-Auth0-Migration-Key header
  AUTH0_EMAIL          Username email (positional argument overrides)
  AUTH0_PASSWORD       Password; prompts without echo if unset in a terminal

Optional exported variables:
  AUTH0_MIGRATION_URL  Default:
    https://devtest03.boardroomlimited.com.au/CIAM-48/EmployeeServe/internal/auth0/validate

Examples (from this folder):
  export AUTH0_MIGRATION_KEY='your-migration-key'
  ./validate-lazy-migration.sh 'user@example.com'

For noninteractive use, export AUTH0_EMAIL and AUTH0_PASSWORD as well.

The response is printed to stdout; HTTP/network errors go to stderr and return
a nonzero exit status. The migration key is not printed or stored in this script.
EOF
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then usage; exit 0; fi
[[ $# -le 1 ]] || fail 'Expected at most one email address. Use --help.'
for dependency in curl python3; do
  command -v "$dependency" >/dev/null 2>&1 || fail "$dependency is required."
done
[[ -n "${AUTH0_MIGRATION_KEY:-}" ]] || fail 'Export AUTH0_MIGRATION_KEY.'
export AUTH0_EMAIL="${1:-${AUTH0_EMAIL:-}}"
[[ -n "$AUTH0_EMAIL" ]] || fail 'Supply an email argument or export AUTH0_EMAIL.'
if [[ -z "${AUTH0_PASSWORD:-}" ]]; then
  [[ -t 0 ]] || fail 'Export AUTH0_PASSWORD for noninteractive use.'
  IFS= read -r -s -p 'Password: ' AUTH0_PASSWORD
  printf '\n' >&2
fi
[[ -n "$AUTH0_PASSWORD" ]] || fail 'Password cannot be empty.'
export AUTH0_PASSWORD
[[ "$AUTH0_MIGRATION_KEY" != *$'\r'* && "$AUTH0_MIGRATION_KEY" != *$'\n'* ]] ||
  fail 'AUTH0_MIGRATION_KEY must be a single line.'
url="${AUTH0_MIGRATION_URL:-https://devtest03.boardroomlimited.com.au/CIAM-48/EmployeeServe/internal/auth0/validate}"
[[ "$url" == https://?* && "$url" != *$'\r'* && "$url" != *$'\n'* ]] ||
  fail 'AUTH0_MIGRATION_URL must be an HTTPS URL.'

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-lazy-migration.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
# Keep the migration key out of curl's command-line arguments.
printf 'X-Auth0-Migration-Key: %s\n' "$AUTH0_MIGRATION_KEY" > "$request_dir/headers"
python3 - <<'PY' > "$request_dir/payload"
import json
import os

print(json.dumps({
    'username': os.environ['AUTH0_EMAIL'],
    'password': os.environ['AUTH0_PASSWORD'],
}))
PY
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "$url"
  --header 'Content-Type: application/json'
  --header "@${request_dir}/headers"
  --data-binary "@${request_dir}/payload"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if ! status=$(curl "${args[@]}"); then
  fail 'Lazy migration validation request failed before receiving a complete response.'
fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Lazy migration validation failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  exit 1
fi
cat "$request_dir/response"
printf '\n'

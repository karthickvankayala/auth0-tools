#!/usr/bin/env bash
# Exchange a browser authorization code using Auth0's /oauth/token endpoint.
set -euo pipefail
# Prevent inherited xtrace from printing credentials.
set +x

usage() {
  cat <<'EOF'
Usage: get-token.sh [AUTHORIZATION_CODE]

Required environment variables:
  AUTH0_DOMAIN         Tenant/custom domain, e.g. example.au.auth0.com
  AUTH0_CLIENT_ID      Application client ID
  AUTH0_REDIRECT_URI   Exact redirect URI used for browser authorization

Optional environment variables:
  AUTH0_CLIENT_SECRET  Client secret for a confidential application
  AUTH0_CODE_VERIFIER  Original PKCE verifier, if login used PKCE
  AUTH0_AUTH_CODE      Authorization code (alternative to argument/prompt)

Example (run these commands in your terminal; this help text does not set variables):
  export AUTH0_DOMAIN='boardroomlimited.au.auth0.com'
  export AUTH0_CLIENT_ID='Z3Q2iuLcQPWgycewxWYNOFNDkDlBZGCX'
  export AUTH0_REDIRECT_URI='https://devtest03.boardroomlimited.com.au/CIAM-2/EmployeeServe/auth0/callback'
  export AUTH0_CLIENT_SECRET='your-client-secret'
  ./get-token.sh

If no code is supplied, the script prompts without echoing it.
The JSON token response is written to stdout; errors go to stderr.
EOF
}

fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }

if [[ "${1:-}" == '--help' || "${1:-}" == '-h' ]]; then
  usage
  exit 0
fi
[[ $# -le 1 ]] || fail 'Expected at most one authorization code. Use --help for usage.'
command -v curl >/dev/null 2>&1 || fail 'curl is required.'

[[ -n "${AUTH0_DOMAIN:-}" ]] || fail 'Set AUTH0_DOMAIN.'
[[ -n "${AUTH0_CLIENT_ID:-}" ]] || fail 'Set AUTH0_CLIENT_ID.'
[[ -n "${AUTH0_REDIRECT_URI:-}" ]] || fail 'Set AUTH0_REDIRECT_URI.'

domain="${AUTH0_DOMAIN#https://}"
domain="${domain%/}"
[[ "$domain" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*(:[0-9]+)?$ ]] ||
  fail 'AUTH0_DOMAIN must be a hostname, optionally prefixed with https://.'

code="${1:-${AUTH0_AUTH_CODE:-}}"
if [[ -z "$code" ]]; then
  [[ -t 0 ]] || fail 'Supply a code as an argument or set AUTH0_AUTH_CODE.'
  IFS= read -r -s -p 'Authorization code: ' code
  printf '\n' >&2
fi
[[ -n "$code" ]] || fail 'Authorization code cannot be empty.'

umask 077
request_dir=$(mktemp -d "${TMPDIR:-/tmp}/auth0-token.XXXXXXXX")
trap 'rm -rf "$request_dir"' EXIT
# Read sensitive fields from private files so they do not appear in curl argv.
printf '%s' "$code" > "$request_dir/code"
args=(
  --silent --show-error --connect-timeout 15 --max-time 60
  --request POST --url "https://${domain}/oauth/token"
  --header 'Content-Type: application/x-www-form-urlencoded'
  --data-urlencode 'grant_type=authorization_code'
  --data-urlencode "client_id=${AUTH0_CLIENT_ID}"
  --data-urlencode "redirect_uri=${AUTH0_REDIRECT_URI}"
  --data-urlencode "code@${request_dir}/code"
  --output "$request_dir/response" --write-out '%{http_code}'
)
if [[ -n "${AUTH0_CLIENT_SECRET:-}" ]]; then
  printf '%s' "$AUTH0_CLIENT_SECRET" > "$request_dir/secret"
  args+=(--data-urlencode "client_secret@${request_dir}/secret")
fi
if [[ -n "${AUTH0_CODE_VERIFIER:-}" ]]; then
  printf '%s' "$AUTH0_CODE_VERIFIER" > "$request_dir/verifier"
  args+=(--data-urlencode "code_verifier@${request_dir}/verifier")
fi

if ! status=$(curl "${args[@]}"); then
  fail 'Token request failed before receiving a complete response.'
fi
if [[ "$status" != 2[0-9][0-9] ]]; then
  printf 'Auth0 token request failed (HTTP %s):\n' "$status" >&2
  cat "$request_dir/response" >&2
  printf '\n' >&2
  exit 1
fi
cat "$request_dir/response"
printf '\n'

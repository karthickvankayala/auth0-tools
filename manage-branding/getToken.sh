#!/usr/bin/env bash
# Source this file so exports remain available to deploy.sh:
#   source ./getToken.sh && bash ./deploy.sh

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo "Run: source ./getToken.sh && bash ./deploy.sh" >&2
  exit 1
fi

_auth0_get_token() {
  local token_domain="auth.dev.employeeserve.com.au"
  local response access_token

  # Do not leave an old token available if this request fails.
  unset AUTH0_MANAGEMENT_TOKEN

  if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 is required to parse the token response." >&2
    return 1
  fi

  if ! response="$(
    curl --fail-with-body --silent --show-error --request POST \
      --url "https://${token_domain}/oauth/token" \
      --header 'Content-Type: application/json' \
      --data '{
        "grant_type": "client_credentials",
        "client_id": "yp3oBe1i1POAKIQXyQRA1M3RrlZTmJgd",
        "client_secret": "rNLSk0o-BBGrLoXK0OV-xugaXPXPfjJdvmn3AlpsyVB3yAR9teuJjT_PU4uPYs5N",
        "audience": "https://boardroomlimited.au.auth0.com/api/v2/"
      }'
  )"; then
    echo "Failed to request an Auth0 Management API token." >&2
    return 1
  fi

  if ! access_token="$(printf '%s' "$response" | python3 -c '
import json
import sys
try:
    payload = json.load(sys.stdin)
    token = payload.get("access_token") if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token or any(c.isspace() for c in token):
        raise ValueError("missing or invalid access_token")
except (ValueError, TypeError):
    print("Token response is not valid JSON with a nonempty access_token.", file=sys.stderr)
    sys.exit(1)
sys.stdout.write(token)
')"; then
    return 1
  fi

  export AUTH0_DOMAIN="$token_domain"
  export AUTH0_MANAGEMENT_TOKEN="$access_token"
  echo "Auth0 token exported. You can now run deploy.sh."
}

# Clean up the helper without changing the calling shell's options.
if _auth0_get_token; then
  unset -f _auth0_get_token
  return 0
else
  unset -f _auth0_get_token
  return 1
fi

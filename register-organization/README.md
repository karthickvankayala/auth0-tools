# Create Auth0 organizations from YAML

`create-organizations.sh` runs a Python helper that validates the entire YAML file, checks each organization by name, and creates missing organizations through the Auth0 Management API. Existing organizations are skipped, never updated or deleted. It prints names, organization IDs and HTTP status codes, without printing the access token.

## Setup

From `auth0-tools/register-organization`:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Edit `organizations.yaml` with real names, URLs and optional existing connection IDs. The wrapper uses this folder's `.venv`, then `../manage-branding/.venv`, then `python3`. Set `PYTHON_BIN` to choose a different interpreter.

## Preview without creating anything

```bash
bash ./create-organizations.sh ./organizations.yaml --dry-run
```

Dry run validates and prints payloads locally. It does not check whether organizations or connection IDs exist, and does not require credentials. Metadata appears in the preview, so do not store secrets there.

## Create organizations

Use a Management API access token with **`read:organizations` and `create:organizations`** permissions. The request hostname must match the domain that issued the token. Use the canonical Management API audience even when requesting tokens through a custom domain.

```bash
export AUTH0_DOMAIN="your-tenant.au.auth0.com"
export AUTH0_MANAGEMENT_TOKEN="your-management-api-access-token"
bash ./create-organizations.sh ./organizations.yaml
```

If a token is already exported in the same terminal (for example by sourcing `../manage-branding/getToken.sh`), reuse it if it has the required scopes. The existing branding token's `update:branding` permission alone is insufficient.

Example output:

```text
Checking example-company...
Created example-company: org_... (HTTP 201)
Checking another-company...
Skipped another-company: org_... (already exists, HTTP 200)
Completed: 1 created, 1 skipped.
```

The API generates IDs. Use the returned IDs as keys in `../manage-branding/branding.yaml` when configuring the Universal Login template.

## YAML fields

The root must contain an `organizations` list. Each entry supports:

- `name` (required): unique name, 1–50 lowercase letters, digits, underscores or hyphens.
- `display_name`: friendly name, 1–255 characters.
- `branding.logo_url`: HTTPS logo URL.
- `branding.colors.primary` and `branding.colors.page_background`: quoted six-digit hex colors.
- `metadata`: up to 25 properties with string values (up to 255 characters). Quote numeric-looking values.
- `enabled_connections`: up to 10 existing `connection_id` values, with optional boolean `assign_membership_on_login`, `show_as_button`, and `is_signup_enabled` settings. Enabling membership/signup changes who can join, so set these deliberately.

This input is different from the Universal Login branding YAML: creation uses organization **names**, while the template uses generated organization **IDs**. Custom CSS fields such as `widget_color`, `form_logo`, and background images belong in the template branding YAML, not this creation payload.

## Failures and reruns

All local validation finishes before the first API request. API failures stop the run with a nonzero exit code; earlier successful creations remain in the tenant. Correct the issue and rerun: existing names are skipped. HTTP 401/403 indicates a token/domain/permission issue; HTTP 429 indicates rate limiting. The script spaces requests by one second and retries HTTP 429 up to five times using exponential backoff, honoring longer Retry-After/rate-limit-reset waits. If a server-advised wait exceeds 60 seconds, it stops and asks you to rerun later. Requests time out after 30 seconds; network errors and other HTTP statuses are not automatically retried. After an ambiguous network failure, rerunning checks the name before creating again. Skipping an existing organization does not compare or synchronize its settings.

## Local tests

```bash
.venv/bin/python -m unittest test_create_organizations.py
```

Tests mock API calls and do not contact Auth0.

API reference: https://auth0.com/docs/api/management/v2/organizations/post-organizations


To run more slowly when other processes share the tenant's rate limits:

```bash
bash ./create-organizations.sh ./organizations.yaml --request-interval 2 --max-retries 5
```

A failed batch can be rerun using the same YAML: organizations already created are skipped.

## Enable a database connection for all organizations in YAML

`enable-organization-connection.sh` reads the names in `organizations.yaml`, resolves each name to its Auth0 ID, and uses curl to enable the specified existing connection. It does not create organizations or database connections. Unrelated organization connections remain unchanged.

Preview first (no credentials or network calls):

```bash
bash ./enable-organization-connection.sh ./organizations.yaml \
  --connection-id con_YOUR_DATABASE_CONNECTION_ID --dry-run
```

Then, with `AUTH0_DOMAIN` and `AUTH0_MANAGEMENT_TOKEN` exported:

```bash
bash ./enable-organization-connection.sh ./organizations.yaml \
  --connection-id con_YOUR_DATABASE_CONNECTION_ID
```

Alternatively export `AUTH0_CONNECTION_ID` instead of passing `--connection-id`.

Required token permissions:

- `read:organizations`: resolve names.
- `read:organization_connections`: detect connections already enabled.
- `create:organization_connections`: enable missing connections.
- `update:organization_connections`: additionally needed for `--update-existing`.

By default automatic membership and signup are **disabled**, and existing enabled connections are skipped without changing their settings. To automatically grant organization membership to users authenticating with this database connection, pass `--assign-membership-on-login`. To also permit self-service signup, add `--enable-signup` (requires automatic membership). These options apply across every organization in the input file.

Use `--update-existing` to apply the chosen settings to existing connections too; omitting the membership/signup flags with this option sets both to false.

```bash
bash ./enable-organization-connection.sh ./organizations.yaml \
  --connection-id con_YOUR_DATABASE_CONNECTION_ID \
  --assign-membership-on-login --update-existing
```

The script resolves all names before changing connections, uses one-second request pacing, and retries HTTP 429 through the shared client. Use `--request-interval 2` to slow it further. Later API errors can leave a partially completed batch; rerun to skip completed additions. The local dry run cannot verify IDs or permissions. Ensure the database connection is also enabled for the application that uses it.

```bash
.venv/bin/python -m unittest test_enable_connection.py
```

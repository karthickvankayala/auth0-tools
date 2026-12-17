# Environment-specific Auth0 branding

Supported environments: `dev`, `sandbox`, `staging`, and `prod`. Each environment uses local credentials and its own organization inventory.

## One-time setup

After cloning `auth0-tools`, run these commands from the repository root. They create the local `.venv` used by the commands below and install the project dependencies.

```bash
cd manage-branding
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Before running sync or deploy, set up local credentials for your target environment using [Credentials and domains](#credentials-and-domains).

## Ownership and deployment order

Use the main `auth0-config` project and `a0deploy import` to create and manage organizations, their enabled connections, membership/signup settings, and other organization configuration. Keep those settings together in the version-controlled tenant configuration so organization deployments include their connection assignments.

This project manages the Universal Login branding template using `branding.shared.yaml`. It does not create organizations or change their connection assignments. The `organizations.yaml` inventories contain only tenant-specific IDs and display names for resolving branding; they are not complete organization deployment configurations.

After importing organizations through `a0deploy`, run:

```bash
.venv/bin/python manage_environment.py --env prod sync
.venv/bin/python manage_environment.py --env prod build
bash ./deploy.sh --env prod
```

Replace `prod` with the intended environment. Sync reads existing organizations; build generates local files; deploy uploads the branding template. New organizations must exist before their branding can be built.

## Configuration layout

- `branding.shared.yaml`: shared defaults and organization branding keyed by **organization name**, independent of tenant IDs. Edit this for branding changes across environments.
- `environments/<env>.json`: selects the local credential file `credentials/<env>.json`.
- `credentials/<env>.json`: local domain, client ID, and client secret, ignored by Git. Use `credentials/environment.json` as the setup template on another machine.
- `environments/<env>/organizations.yaml`: fetched tenant domain and name-to-ID inventory. Never copy IDs between tenants.
- `environments/<env>/overrides.yaml`: optional environment-specific defaults and per-name overrides.
- `universal_login.template.html`: common Liquid/CSS source.
- `build/<env>/branding.yaml`: resolved configuration keyed by that tenant's organization IDs.
- `build/<env>/universal_login.html`: generated deployable template (build outputs are ignored by Git).

Use `manage_environment.py` and `deploy.sh` for all sync, build, and deployment operations. `build_template.py` provides the shared compiler; `fetch_organizations.py` provides organization pagination. Historical issuer input files remain in `source-files/` for reference and are not used by the build.

`auth0_client.py` provides the local API transport. The branding workflow has no dependency on the separate organization-registration scripts.

## Sync, build, deploy

Select the environment explicitly on every command:

```bash
# Read organization IDs from the selected tenant; does not change Auth0.
.venv/bin/python manage_environment.py --env dev sync

# Local build only; no network or token required.
.venv/bin/python manage_environment.py --env dev build

# Rebuild and upload to the selected tenant.
bash ./deploy.sh --env dev
```

Replace `dev` with `sandbox`, `staging`, or `prod`. Run sync for each environment before its first build and after organizations are added, deleted, or recreated. Sync refreshes only the inventory, not branding. It uses checkpoint pagination and rate-limit retries, so inventories can exceed 1,000 organizations.

A build stops if the inventory belongs to another domain, is empty, or omits an organization in the shared branding file. If the selected tenant intentionally contains only a subset, use `--allow-missing` on build and deployment:

```bash
.venv/bin/python manage_environment.py --env staging build --allow-missing
bash ./deploy.sh --env staging --allow-missing
```

Tenant organizations without shared overrides use defaults. The build reports how many shared organizations were omitted. IDs with branding overrides generate Liquid conditions; labels are not emitted into CSS. Output is capped at 102400 bytes; all organizations share one stylesheet to limit growth.

## Credentials and domains

The environment's referenced JSON supplies `AUTH0_DOMAIN`, `AUTH0_CLIENT_ID`, and `AUTH0_CLIENT_SECRET`. Each environment reads these from `credentials/<env>.json` and does not require the `auth0-config` project. Apply credential rotations here too. Keep credential files private. On another machine, copy `credentials/environment.json` to `credentials/<env>.json` and fill in the values. You can override credentials using environment-specific variables, for example:

```bash
export AUTH0_DEV_CLIENT_ID="your-client-id"
export AUTH0_DEV_CLIENT_SECRET="your-client-secret"
```

Use `AUTH0_SANDBOX_*`, `AUTH0_STAGING_*`, or `AUTH0_PROD_*` for other environments. Each sync/deploy obtains a fresh token from the selected tenant domain, with its matching Management API audience. Generic `AUTH0_DOMAIN`, `AUTH0_MANAGEMENT_TOKEN`, and generic credential exports are deliberately ignored to prevent an old terminal token from selecting another environment. Tokens are not printed or persisted.

The application needs `read:organizations` for sync and `update:branding` for deployment. Configure a custom domain and New Universal Login for page-template customization. Management API requests use the canonical tenant domain from the environment JSON.

Production uses `credentials/prod.json`; the tool rejects placeholder domains and credentials.

## Per-environment branding overrides

Example `environments/staging/overrides.yaml`:

```yaml
defaults:
  field_spacing: 12
organizations:
  dexus:
    widget_color: '#123456'
    background_image: https://cdn.example.com/staging/background.jpg
```

Resolution order: shared defaults, environment defaults, shared organization values, environment organization values. Omitted fields inherit; explicit `null` disables that override. Organization names must already exist in shared branding. Display names come from the selected tenant's inventory.

Supported branding fields: `background_image`, `form_logo`, `widget_color`, `widget_text_color`, `button_color`, `button_text_color`, `resend_text_color`, `checkable_color`, `checkable_background`, and `field_spacing`. Quote six-digit hex colors and use HTTPS image URLs. `button_color` also accepts eight-digit hex colors with alpha. `widget_text_color` controls widget headings, labels, and inherited Forms text; button-label colours remain independently configured. `checkable_color: widget` follows `widget_color`. Spacing is an integer from 0 to 128.

The Forms logo override affects all Forms image blocks. The existing Jump/Resend distinction and checkbox/radio styling are retained. CSS selectors rely on Auth0's markup and may require maintenance after updates.

## Verification

```bash
.venv/bin/python -m unittest discover -p 'test_*.py'
```

Tests cover shared branding builds, tenant isolation, overrides, missing organizations, selected credentials, pagination, and 250-organization builds in separate environments. No live requests are made by tests. After deployment, verify non-organization login and several organization flows, including Forms, logo, Resend/Jump, and checkbox/radio states.

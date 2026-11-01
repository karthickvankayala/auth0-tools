# Legacy single-environment workflow (archived)

Use README.md for the current environment-specific commands.

# Deploy the Auth0 Universal Login template

## Files

- `branding.yaml`: default branding and overrides keyed by organization ID.
- `universal_login.template.html`: shared Liquid/HTML/CSS source.
- `build_template.py`: validates YAML and generates the deployable HTML.
- `universal_login.html`: generated artifact; do not edit directly.
- `requirements.txt`: pinned build dependency.
- `test_build_template.py`: local validation tests.
- `getToken.sh`: requests a Management API token and exports `AUTH0_MANAGEMENT_TOKEN` and the matching `AUTH0_DOMAIN`.
- `deploy.sh`: builds the template, then uploads it and reports the HTTP status. Build failures prevent uploads.

## Prerequisites

- Bash, curl, and Python 3.
- A configured Auth0 custom domain and New Universal Login.
- A machine-to-machine application authorized for the Auth0 Management API with `update:branding` permission.
- Valid client credentials and the correct Management API audience in `getToken.sh`.

The current token script uses credentials in its JSON request; it does not read `CLIENT_ID` or `CLIENT_SECRET` environment variables. Exporting those variables alone will not change the credentials it sends. Keep real secrets out of committed files and documentation.

## Run the deployment

1. Open a terminal and go to this folder:

   ```bash
   cd /Users/kvankayala/Documents/repos/auth0-tools/manage-branding
   ```

2. Complete the one-time setup below, then save your changes to `branding.yaml` or `universal_login.template.html`.

3. Obtain the token and deploy in the same terminal:

   ```bash
   source ./getToken.sh && bash ./deploy.sh
   ```

Use `source` for `getToken.sh` so the exported variables remain available in your current shell. Running it with `bash` cannot export variables back to that shell. The `&&` prevents deployment if the token request fails.

Expected successful output (the HTTP code is reported from the actual response):

```text
Auth0 token exported. You can now run deploy.sh.
Deployment started: uploading Universal Login template to auth.dev.employeeserve.com.au
Deployment completed successfully (HTTP 201).
```

The deployment replaces the tenant's shared Universal Login template. Open a fresh login flow with the intended organization to verify its background and button colors.

## Run the steps separately

In the same terminal session:

```bash
source ./getToken.sh
# Continue only if the token request succeeded.
bash ./deploy.sh
```

If the exported token is still valid, you can rerun `bash ./deploy.sh` after another branding edit. Source `getToken.sh` again when the token expires or you open a new terminal.

## Troubleshooting

- **HTTP 401:** obtain a fresh Management API token. The token-request domain and upload domain must match; the audience remains the tenant's Management API identifier.
- **HTTP 403:** check that the application is authorized for `update:branding`.
- **HTTP 400 / invalid template:** confirm the uploaded file contains exactly one `{%- auth0:head -%}` tag and at least one `{%- auth0:widget -%}` tag. The filename is `universal_login.html` (with an underscore).
- **HTTP 000:** curl did not receive an HTTP response; check its error message for connection or DNS issues.
- **Colors do not change:** verify the login uses the organization ID configured in the template and inspect the rendered CSS variables.

On an HTTP failure, `deploy.sh` prints the status and response body and exits with a nonzero status. On a transport failure, it reports curl's exit code. You can inspect the previous command's exit status immediately with `echo $?`; `0` indicates success.


## One-time build setup

Run from this folder:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Deployment uses `.venv/bin/python` when available, otherwise `python3`. Set `PYTHON_BIN` to use another Python interpreter with PyYAML installed.

## Maintain organization branding

Auth0 renders Liquid, not local YAML. The build generates default assignments and a `case organization.id` block, followed by one shared stylesheet. Changes require rebuilding and deploying.

The current YAML includes the existing organization. Add more real organization IDs under the same `organizations` mapping:

```yaml
organizations:
  org_YourActualId:
    background_image: https://cdn.example.com/login/background.jpg
    form_logo: https://cdn.example.com/logos/company.png
    widget_color: '#123456'
    button_color: '#FFFFFF'
    button_text_color: '#000000'
    resend_text_color: '#FFFFFF'
    checkable_color: widget
    checkable_background: '#FFFFFF'
    field_spacing: 16
```

Keep existing entries; do not add a second `organizations` key. Organization values inherit `defaults` when omitted. Explicit `null` disables an override and preserves the Auth0 styling or Forms image. Unknown organizations and logins without an organization use defaults. This does not fetch organizations or update Dashboard branding settings.

| Field | Purpose |
| --- | --- |
| `background_image` | Full-page HTTPS background image |
| `form_logo` | Forms image override; null retains the image configured in Forms |
| `widget_color` | Widget background |
| `button_color` | Primary color and filled Forms button background |
| `button_text_color` | Primary/Forms button text |
| `resend_text_color` | Resend text with transparent, link-like styling |
| `checkable_color` | Checkbox/radio selection; `widget` follows `widget_color` |
| `checkable_background` | Unchecked checkbox/radio background |
| `field_spacing` | Forms bottom spacing in pixels, 0–128 |

Quote six-digit hex colors; unquoted `#` begins a YAML comment. `checkable_color: widget` requires a configured `widget_color`. Default selections are purple (`#2e1963`) and field spacing is 16px. Organization colors, Jump/Resend behavior, checkbox/radio styling, and the organization logo are preserved.

The logo override applies to all Forms image blocks, as before. Use a dedicated selector if a form includes images other than its logo. CSS selectors depend on Auth0 markup and may need maintenance. The primary-color variable may also affect other elements consuming it. Keep credentials out of the branding YAML.

## Build and test without deploying

```bash
.venv/bin/python build_template.py
.venv/bin/python -m unittest test_build_template.py
```

Optional alternate paths:

```bash
.venv/bin/python build_template.py --config branding.yaml --output /tmp/universal-login-preview.html
```

Output remains Liquid and needs Auth0 rendering to show the login widget. The builder rejects duplicate keys, invalid organization IDs, unknown fields, invalid colors/URLs, missing required Auth0 tags, and output over a conservative 102400-byte limit. Tests need no tenant credentials.

Deploy as usual:

```bash
source ./getToken.sh && bash ./deploy.sh
```

Verify a login without an organization, a configured organization, and an unknown organization, including Forms with Resend/Jump buttons and checkbox/radio controls.


## Refresh organization IDs and labels

`branding.yaml` includes `name` and `display_name` under each Auth0 organization ID for readability. These are descriptive only and are excluded from generated Liquid/CSS. Missing Auth0 display names are recorded as empty strings. New entries inherit defaults until branding overrides are added.

Fetch all organizations using checkpoint pagination (requires `read:organizations`):

```bash
source ./getToken.sh && .venv/bin/python fetch_organizations.py
```

This reads Auth0 and updates the local YAML only. It preserves defaults and existing branding overrides, retains existing IDs absent from the response, and refreshes names/display names. All pages must succeed before the file is replaced. It uses the rate-limited client in `../register-organization/create_organizations.py`. Run `build_template.py` afterward to regenerate HTML; no deployment is performed by the fetch script.

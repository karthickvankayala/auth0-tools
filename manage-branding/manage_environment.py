#!/usr/bin/env python3
"""Environment-specific Auth0 branding: sync, build, or deploy."""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.error import HTTPError
import yaml
from build_template import UniqueLoader, compile_template

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'register-organization'))
from create_organizations import Auth0Client, NoRedirect
from fetch_organizations import fetch_all


def read_yaml(path):
    return yaml.load(path.read_text(), Loader=UniqueLoader)


def save_yaml(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
    temporary.replace(path)


def environment(name):
    if name not in ('dev', 'sandbox', 'staging', 'prod'):
        raise ValueError('Select dev, sandbox, staging, or prod')
    settings = json.loads((ROOT / 'environments' / (name + '.json')).read_text())
    path = (ROOT / settings['tenant_config']).resolve()
    tenant = json.loads(path.read_text())
    domain = tenant.get('AUTH0_DOMAIN', '')
    if not re.fullmatch(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', domain) or 'REPLACE' in domain:
        raise ValueError(f'{name}: configure a real AUTH0_DOMAIN in {path}')
    return settings, tenant, domain


def get_client(name, tenant, domain):
    prefix = 'AUTH0_' + name.upper() + '_'
    client_id = os.environ.get(prefix + 'CLIENT_ID') or tenant.get('AUTH0_CLIENT_ID')
    secret = os.environ.get(prefix + 'CLIENT_SECRET') or tenant.get('AUTH0_CLIENT_SECRET')
    if not client_id or not secret or any(str(v).startswith(('##', '${', 'REPLACE')) for v in (client_id, secret)):
        raise ValueError(f'{name}: set {prefix}CLIENT_ID and {prefix}CLIENT_SECRET or configure them in the tenant JSON')
    payload = {'grant_type': 'client_credentials', 'client_id': client_id,
               'client_secret': secret, 'audience': f'https://{domain}/api/v2/'}
    request = Request(f'https://{domain}/oauth/token', data=json.dumps(payload).encode(),
                      headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            token = json.load(response).get('access_token')
    except HTTPError as error:
        raise ValueError(f'{name}: token request failed (HTTP {error.code}); check credentials and API grants') from error
    if not isinstance(token, str) or not token:
        raise ValueError('Token endpoint returned no access_token')
    return Auth0Client(domain, token)


def resolve(shared, inventory, overrides, domain, allow_missing=False):
    if inventory.get('domain') != domain:
        raise ValueError('Inventory domain does not match selected tenant; run sync first')
    available = inventory.get('organizations')
    if not isinstance(available, dict) or not available:
        raise ValueError('No organization inventory; run sync for this environment first')
    if set(shared) != {'defaults', 'organizations'} or set(overrides) - {'defaults', 'organizations'}:
        raise ValueError('Shared branding/overrides require defaults and organizations mappings')
    defaults = {**shared['defaults'], **overrides.get('defaults', {})}
    brands = shared['organizations']
    custom = overrides.get('organizations', {})
    if set(custom) - set(brands):
        raise ValueError('Environment overrides reference names absent from shared branding')
    missing = sorted(set(brands) - set(available))
    if missing and not allow_missing:
        raise ValueError(f'{len(missing)} branded organizations absent from tenant (first: {", ".join(missing[:5])}); sync or explicitly use --allow-missing')
    entries = {}
    for name, record in available.items():
        if not re.fullmatch(r'[a-z0-9_-]{1,50}', name):
            raise ValueError(f'Invalid organization name: {name}')
        org_id = record.get('id')
        if not isinstance(org_id, str) or not re.fullmatch(r'org_[A-Za-z0-9]+', org_id) or org_id in entries:
            raise ValueError('Invalid or duplicate organization ID in inventory')
        brand = {**brands.get(name, {}), **custom.get(name, {})}
        entries[org_id] = {**brand, 'name': name, 'display_name': record.get('display_name', '')}
    return {'defaults': defaults, 'organizations': entries}, missing


def build(name, settings, domain, allow_missing=False):
    directory = ROOT / 'environments' / name
    resolved, missing = resolve(read_yaml(ROOT / 'branding.shared.yaml'),
                                read_yaml(directory / 'organizations.yaml'),
                                read_yaml(directory / 'overrides.yaml'), domain, allow_missing)
    html = compile_template(resolved, (ROOT / 'universal_login.template.html').read_text())
    output = ROOT / 'build' / name
    save_yaml(output / 'branding.yaml', resolved)
    (output / 'universal_login.html').write_text(html)
    print(f'Built {name} ({domain}): {len(resolved["organizations"])} organizations, {len(html.encode())} bytes; {len(missing)} omitted.')
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env', required=True, choices=('dev', 'sandbox', 'staging', 'prod'))
    parser.add_argument('command', choices=('sync', 'build', 'deploy'))
    parser.add_argument('--allow-missing', action='store_true', help='Build only organizations present in the selected tenant')
    args = parser.parse_args()
    try:
        settings, tenant, domain = environment(args.env)
        if args.command == 'sync':
            client = get_client(args.env, tenant, domain)
            rows = fetch_all(client)
            inventory = {}
            for row in rows:
                name = row['name']
                if name in inventory:
                    raise ValueError('Duplicate organization name returned by API')
                inventory[name] = {'id': row['id'], 'display_name': row.get('display_name') or ''}
            save_yaml(ROOT / 'environments' / args.env / 'organizations.yaml',
                      {'domain': domain, 'organizations': dict(sorted(inventory.items()))})
            print(f'Synced {len(inventory)} organization IDs from {args.env} ({domain}). Branding was not changed.')
        else:
            html = build(args.env, settings, domain, args.allow_missing)
            if args.command == 'deploy':
                client = get_client(args.env, tenant, domain)
                print(f'Deployment started: {args.env} ({domain})', flush=True)
                status, data = client.request('PUT', '/branding/templates/universal-login', {'template': html})
                if status not in (200, 201, 204):
                    raise ValueError(f'Deployment failed (HTTP {status}): {data}')
                print(f'Deployment completed: {args.env} (HTTP {status}).')
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, yaml.YAMLError) as error:
        sys.exit(f'Failed: {error}')


if __name__ == '__main__':
    main()

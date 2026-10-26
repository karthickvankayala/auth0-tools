#!/usr/bin/env python3
"""Fetch Auth0 organization labels and IDs without changing existing branding."""
import copy
import os
import sys
from pathlib import Path
from urllib.parse import urlencode
import yaml
from build_template import UniqueLoader, compile_template

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'register-organization'))
from create_organizations import Auth0Client


def fetch_all(client):
    organizations = []
    cursor = None
    seen = set()
    while True:
        query = {'take': 100}
        if cursor:
            query['from'] = cursor
        status, data = client.request('GET', '/organizations?' + urlencode(query))
        if status != 200 or not isinstance(data, dict) or not isinstance(data.get('organizations'), list):
            raise ValueError(f'Organization fetch failed (HTTP {status}): {data}')
        organizations.extend(data['organizations'])
        cursor = data.get('next')
        if not cursor:
            return organizations
        if cursor in seen:
            raise ValueError('Repeated pagination cursor; branding file was not changed')
        seen.add(cursor)


def merge(config, organizations):
    result = copy.deepcopy(config)
    entries = result['organizations']
    for org in organizations:
        org_id = org['id']
        existing = entries.get(org_id, {})
        entries[org_id] = {
            'name': org['name'],
            'display_name': org.get('display_name') or '',
            **{key: value for key, value in existing.items() if key not in ('name', 'display_name')},
        }
    result['organizations'] = dict(sorted(entries.items(), key=lambda item: (item[1].get('name', ''), item[0])))
    return result


def main():
    target = ROOT / 'branding.yaml'
    config = yaml.load(target.read_text(), Loader=UniqueLoader)
    client = Auth0Client(os.environ.get('AUTH0_DOMAIN', ''), os.environ.get('AUTH0_MANAGEMENT_TOKEN', ''))
    organizations = fetch_all(client)
    result = merge(config, organizations)
    compile_template(result, (ROOT / 'universal_login.template.html').read_text())
    # Save only after all pages and validation succeed.
    temporary = target.with_suffix('.yaml.tmp')
    temporary.write_text(yaml.safe_dump(result, sort_keys=False, allow_unicode=True))
    temporary.replace(target)
    print(f'Fetched {len(organizations)} organizations. Saved {len(result["organizations"])} entries; existing branding preserved.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, RuntimeError, yaml.YAMLError) as error:
        sys.exit(f'Failed: {error}')

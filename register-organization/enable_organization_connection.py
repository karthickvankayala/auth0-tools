#!/usr/bin/env python3
"""Enable an existing connection for every organization named in a YAML file."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from email.parser import Parser
from pathlib import Path

from create_organizations import Auth0Client, UniqueLoader, api_error, yaml


def read_names(path):
    data = yaml.load(path.read_text(), Loader=UniqueLoader)
    rows = data.get('organizations') if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError('organizations must be a nonempty list')
    names = []
    for row in rows:
        name = row.get('name') if isinstance(row, dict) else None
        if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9_-]{1,50}', name):
            raise ValueError('Each organization requires a valid lowercase name')
        if name in names:
            raise ValueError(f'Duplicate organization name: {name}')
        names.append(name)
    return names


class CurlClient(Auth0Client):
    """Use curl for HTTP and inherit pacing and bounded 429 retries."""
    def _request_once(self, method, path, payload=None):
        with tempfile.TemporaryDirectory(prefix='auth0-connection-') as directory:
            root = Path(directory)
            response_file, header_file = root / 'response', root / 'headers'
            # Avoid placing the bearer token in the process command line.
            auth_file = root / 'authorization'
            auth_file.write_text('Authorization: Bearer ' + self.token + '\n')
            auth_file.chmod(0o600)
            command = ['curl', '--silent', '--show-error', '--max-time', '30',
                       '--request', method, '--url', self.base + path,
                       '--header', '@' + str(auth_file), '--header', 'Content-Type: application/json',
                       '--output', str(response_file), '--dump-header', str(header_file),
                       '--write-out', '%{http_code}']
            body = None
            if payload is not None:
                command += ['--data-binary', '@-']
                body = json.dumps(payload)
            result = subprocess.run(command, input=body, capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(f'curl failed during {method} {path} (exit {result.returncode}): {result.stderr.strip()}. Rerun to recheck existing connections.')
            try:
                status = int(result.stdout)
                data = json.loads(response_file.read_text() or '{}')
            except (ValueError, OSError):
                raise RuntimeError(f'Invalid API response during {method} {path}')
            headers = {}
            # Select the last HTTP header block (handles proxy/100 responses).
            for block in header_file.read_text().split('\n\n'):
                if block.startswith('HTTP/'):
                    headers = Parser().parsestr(block.split('\n', 1)[1])
            return status, data, headers


def enable_all(names, client, connection_id, membership=False, signup=False, update_existing=False):
    payload = {'connection_id': connection_id, 'assign_membership_on_login': membership,
               'is_signup_enabled': signup}
    # Resolve all names before changing anything; a typo must not leave a partial batch.
    resolved = []
    for name in names:
        status, data = client.request('GET', '/organizations/name/' + name)
        if status != 200:
            api_error(name, status, data)
        org_id = data.get('id') if isinstance(data, dict) else None
        if not isinstance(org_id, str) or not re.fullmatch(r'org_[A-Za-z0-9]+', org_id):
            raise ValueError(f'{name}: response has no valid organization ID')
        resolved.append((name, org_id))
        print(f'Resolved {name}: {org_id}', flush=True)
    counts = {'added': 0, 'updated': 0, 'skipped': 0}
    for name, org_id in resolved:
        base = f'/organizations/{org_id}/enabled_connections'
        item = base + '/' + connection_id
        status, data = client.request('GET', item)
        if status == 200:
            if not update_existing:
                counts['skipped'] += 1
                print(f'Skipped {name}: connection already enabled (settings unchanged).', flush=True)
                continue
            method, path = 'PATCH', item
            body = {key: value for key, value in payload.items() if key != 'connection_id'}
            action = 'updated'
        elif status == 404:
            method, path, body, action = 'POST', base, payload, 'added'
        else:
            api_error(name, status, data)
        status, data = client.request(method, path, body)
        if status == 409 and method == 'POST' and not update_existing:
            status, data = client.request('GET', item)
            if status == 200:
                counts['skipped'] += 1
                print(f'Skipped {name}: connection added concurrently.', flush=True)
                continue
        if status not in ((200, 204) if method == 'PATCH' else (201,)):
            api_error(name, status, data)
        counts[action] += 1
        print(f'{action.title()} {name}: {connection_id} (HTTP {status}).', flush=True)
    print('Completed: ' + ', '.join(f'{count} {action}' for action, count in counts.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('yaml_file', type=Path)
    parser.add_argument('--connection-id', default=os.environ.get('AUTH0_CONNECTION_ID'))
    parser.add_argument('--assign-membership-on-login', action='store_true', help='Automatically grant membership on authentication (default: disabled)')
    parser.add_argument('--enable-signup', action='store_true', help='Enable database signup; requires automatic membership')
    parser.add_argument('--update-existing', action='store_true', help='Apply selected settings to existing connections too (otherwise skip)')
    parser.add_argument('--dry-run', action='store_true', help='Print intended actions without credentials or API requests')
    parser.add_argument('--request-interval', type=float, default=1.0)
    parser.add_argument('--max-retries', type=int, default=5)
    args = parser.parse_args()
    try:
        names = read_names(args.yaml_file)
        if not args.connection_id or not re.fullmatch(r'con_[A-Za-z0-9]+', args.connection_id):
            raise ValueError('Provide --connection-id con_... or export AUTH0_CONNECTION_ID')
        if args.enable_signup and not args.assign_membership_on_login:
            raise ValueError('--enable-signup requires --assign-membership-on-login')
        if args.dry_run:
            print(json.dumps({'organizations': names, 'connection_id': args.connection_id,
                              'assign_membership_on_login': args.assign_membership_on_login,
                              'is_signup_enabled': args.enable_signup, 'update_existing': args.update_existing}, indent=2))
            print(f'Dry run: {len(names)} organizations; no API requests made.')
            return 0
        client = CurlClient(os.environ.get('AUTH0_DOMAIN', ''), os.environ.get('AUTH0_MANAGEMENT_TOKEN', ''),
                            args.request_interval, args.max_retries)
        enable_all(names, client, args.connection_id, args.assign_membership_on_login,
                   args.enable_signup, args.update_existing)
    except (ValueError, RuntimeError, OSError, yaml.YAMLError) as error:
        print(f'Failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

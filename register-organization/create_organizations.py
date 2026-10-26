#!/usr/bin/env python3
"""Create Auth0 organizations from YAML. Existing names are skipped, never updated."""
import argparse
import json
import os
import re
import sys
import time
import math
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

try:
    import yaml
except ImportError:
    sys.exit('Install PyYAML with: python3 -m pip install -r requirements.txt')


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise ValueError('YAML keys must be strings')
        if key in result:
            raise ValueError(f'Duplicate YAML key: {key}')
        result[key] = loader.construct_object(value_node)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def mapping(value, allowed, label):
    if not isinstance(value, dict) or set(value) - set(allowed):
        raise ValueError(f'{label}: expected a mapping with fields {", ".join(allowed)}')


def string(value, label, limit=255):
    if not isinstance(value, str) or not 1 <= len(value) <= limit:
        raise ValueError(f'{label}: expected a nonempty string of at most {limit} characters')


def validate(document):
    mapping(document, ['organizations'], 'YAML')
    orgs = document.get('organizations')
    if not isinstance(orgs, list) or not orgs:
        raise ValueError('organizations must be a nonempty list')
    names = set()
    for org in orgs:
        mapping(org, ['name', 'display_name', 'branding', 'metadata', 'enabled_connections'], 'Organization')
        name = org.get('name')
        if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9_-]{1,50}', name):
            raise ValueError('Organization name must contain 1–50 lowercase letters, digits, underscores or hyphens')
        if name in names:
            raise ValueError(f'Duplicate organization name: {name}')
        names.add(name)
        if 'display_name' in org:
            string(org['display_name'], f'{name}.display_name')
        if 'branding' in org:
            brand = org['branding']
            mapping(brand, ['logo_url', 'colors'], f'{name}.branding')
            if 'logo_url' in brand:
                string(brand['logo_url'], 'logo_url', 2048)
                url = urlsplit(brand['logo_url'])
                if url.scheme != 'https' or not url.hostname or url.username or url.password or any(c.isspace() for c in brand['logo_url']):
                    raise ValueError('logo_url must be a public HTTPS URL without credentials')
            if 'colors' in brand:
                mapping(brand['colors'], ['primary', 'page_background'], 'colors')
                for color in brand['colors'].values():
                    if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
                        raise ValueError('Colors must be quoted six-digit hex values')
        if 'metadata' in org:
            metadata = org['metadata']
            if not isinstance(metadata, dict) or len(metadata) > 25:
                raise ValueError('metadata must contain at most 25 string properties')
            for key, value in metadata.items():
                string(key, 'metadata key')
                if not isinstance(value, str) or len(value) > 255:
                    raise ValueError('metadata values must be strings of at most 255 characters')
        if 'enabled_connections' in org:
            connections = org['enabled_connections']
            if not isinstance(connections, list) or len(connections) > 10:
                raise ValueError('enabled_connections must be a list of at most 10 connections')
            seen = set()
            for connection in connections:
                mapping(connection, ['connection_id', 'assign_membership_on_login', 'show_as_button', 'is_signup_enabled'], 'connection')
                cid = connection.get('connection_id')
                if not isinstance(cid, str) or not re.fullmatch(r'con_[A-Za-z0-9]+', cid) or cid in seen:
                    raise ValueError('Connections require distinct existing con_ IDs')
                seen.add(cid)
                for key in set(connection) - {'connection_id'}:
                    if type(connection[key]) is not bool:
                        raise ValueError(f'{key} must be true or false')
    return orgs


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Auth0Client:
    def __init__(self, domain, token, request_interval=1.0, max_retries=5):
        if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?', domain) or '.' not in domain:
            raise ValueError('AUTH0_DOMAIN must be a hostname without https:// or a path')
        if not token or any(c.isspace() for c in token):
            raise ValueError('Set AUTH0_MANAGEMENT_TOKEN to a valid access token')
        if not math.isfinite(request_interval) or request_interval < 0 or not 0 <= max_retries <= 10:
            raise ValueError('request interval must be finite and nonnegative; max retries must be 0–10')
        self.request_interval = request_interval
        self.max_retries = max_retries
        self.last_request = None
        self.base = f'https://{domain}/api/v2'
        self.token = token
        self.opener = build_opener(NoRedirect())

    def request(self, method, path, payload=None):
        for attempt in range(self.max_retries + 1):
            if self.last_request is not None:
                time.sleep(max(0, self.request_interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            status, data, headers = self._request_once(method, path, payload)
            if status != 429 or attempt == self.max_retries:
                return status, data
            delay = min(2 ** (attempt + 1), 60)
            retry_after = headers.get('Retry-After')
            if retry_after:
                try:
                    advised = float(retry_after)
                except ValueError:
                    try:
                        advised = parsedate_to_datetime(retry_after).timestamp() - time.time()
                    except (ValueError, TypeError, OverflowError):
                        advised = 0
                if math.isfinite(advised):
                    delay = max(delay, advised)
            reset = headers.get('X-RateLimit-Reset')
            if reset:
                try:
                    advised = float(reset) - time.time() + 1
                    if math.isfinite(advised):
                        delay = max(delay, advised)
                except ValueError:
                    pass
            if delay > 60:
                raise RuntimeError(f'Rate limited: server requests a wait of {delay:.0f}s; wait and rerun. Existing organizations will be skipped.')
            print(f'HTTP 429: waiting {delay:.1f}s before retry {attempt + 1}/{self.max_retries} ({method} {path}).', flush=True)
            time.sleep(delay)

    def _request_once(self, method, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode()
        request = Request(self.base + path, data=body, method=method,
                          headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'})
        try:
            with self.opener.open(request, timeout=30) as response:
                status, raw, headers = response.status, response.read(), response.headers
        except HTTPError as error:
            status, raw, headers = error.code, error.read(), error.headers
        except (URLError, TimeoutError, OSError) as error:
            raise RuntimeError(f'Network error during {method} {path}; rerun to check existing names before creating again: {error}') from error
        try:
            data = json.loads(raw) if raw else {}
        except ValueError:
            data = {'message': 'Non-JSON API response'}
        return status, data, headers or {}


def api_error(name, status, data):
    message = data.get('message', 'Unexpected response') if isinstance(data, dict) else 'Unexpected response'
    raise RuntimeError(f'{name}: HTTP {status}: {message}')


def sync(orgs, client):
    created = skipped = 0
    for org in orgs:
        name = org['name']
        print(f'Checking {name}...', flush=True)
        status, data = client.request('GET', '/organizations/name/' + name)
        if status == 200:
            print(f'Skipped {name}: {data.get("id", "unknown ID")} (already exists, HTTP 200)')
            skipped += 1
            continue
        if status != 404:
            api_error(name, status, data)
        status, data = client.request('POST', '/organizations', org)
        # Another process may have created it since the lookup.
        if status == 409:
            status, data = client.request('GET', '/organizations/name/' + name)
            if status == 200:
                print(f'Skipped {name}: {data.get("id", "unknown ID")} (created concurrently)')
                skipped += 1
                continue
        if status != 201 or not isinstance(data, dict) or not data.get('id'):
            api_error(name, status, data)
        print(f'Created {name}: {data["id"]} (HTTP 201)', flush=True)
        created += 1
    print(f'Completed: {created} created, {skipped} skipped.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('yaml_file', type=Path, help='YAML file containing an organizations list')
    parser.add_argument('--dry-run', action='store_true', help='Validate and print payloads; no credentials or network needed')
    parser.add_argument('--request-interval', type=float, default=1.0, help='Minimum seconds between API requests (default: 1)')
    parser.add_argument('--max-retries', type=int, default=5, help='Retries per HTTP 429 response (default: 5, maximum: 10)')
    args = parser.parse_args()
    try:
        orgs = validate(yaml.load(args.yaml_file.read_text(), Loader=UniqueLoader))
        if args.dry_run:
            print(json.dumps({'organizations': orgs}, indent=2))
            print(f'Dry run: {len(orgs)} valid organizations; no API requests made.')
            return
        client = Auth0Client(os.environ.get('AUTH0_DOMAIN', ''), os.environ.get('AUTH0_MANAGEMENT_TOKEN', ''), args.request_interval, args.max_retries)
        sync(orgs, client)
    except (ValueError, OSError, RuntimeError, yaml.YAMLError) as error:
        print(f'Failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

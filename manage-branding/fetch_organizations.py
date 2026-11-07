"""Checkpoint pagination used by the environment-specific organization sync."""
from urllib.parse import urlencode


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

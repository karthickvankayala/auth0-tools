"""Management API transport for branding deployment and read-only organization sync."""
import json
import math
import re
import time
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler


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

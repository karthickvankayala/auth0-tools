import unittest
from unittest.mock import Mock, patch
import yaml
from create_organizations import UniqueLoader, validate, sync, Auth0Client


class OrganizationTests(unittest.TestCase):
    def test_valid(self):
        orgs = [{'name': 'acme', 'metadata': {'code': '123'}, 'enabled_connections': [
            {'connection_id': 'con_abc', 'assign_membership_on_login': False}]}]
        self.assertEqual(validate({'organizations': orgs}), orgs)

    def test_validation(self):
        for org in [{'name': 'UPPER'}, {'name': 'acme', 'metadata': {'code': 123}},
                    {'name': 'acme', 'branding': {'colors': {'primary': '#FFFFF'}}},
                    {'name': 'acme', 'enabled_connections': [{'connection_id': 'con_a', 'show_as_button': 'false'}]},
                    {'name': 'acme', 'widget_color': '#123456'}]:
            with self.subTest(org=org), self.assertRaises(ValueError):
                validate({'organizations': [org]})
        with self.assertRaises(ValueError):
            validate({'organizations': [{'name': 'acme'}, {'name': 'acme'}]})
        with self.assertRaises(ValueError):
            yaml.load('name: first\nname: second', Loader=UniqueLoader)

    def test_skip_then_create(self):
        client = Mock()
        client.request.side_effect = [(200, {'id': 'org_existing'}), (404, {}), (201, {'id': 'org_new'})]
        sync([{'name': 'existing'}, {'name': 'new'}], client)
        self.assertEqual(client.request.call_count, 3)
        client.request.assert_called_with('POST', '/organizations', {'name': 'new'})

    def test_auth_or_rate_limit_failure_stops(self):
        for status in (401, 403, 429, 500):
            client = Mock()
            client.request.return_value = (status, {'message': 'error'})
            with self.assertRaises(RuntimeError):
                sync([{'name': 'first'}, {'name': 'second'}], client)
            self.assertEqual(client.request.call_count, 1)

    def test_conflict_race(self):
        client = Mock()
        client.request.side_effect = [(404, {}), (409, {}), (200, {'id': 'org_race'})]
        sync([{'name': 'race'}], client)
        self.assertEqual(client.request.call_count, 3)

    def test_domain_validation(self):
        for domain in ('', 'https://tenant.auth0.com', 'tenant.auth0.com/path', 'user@tenant.auth0.com'):
            with self.assertRaises(ValueError):
                Auth0Client(domain, 'test-token')


class RetryTests(unittest.TestCase):
    @patch('create_organizations.time.sleep')
    def test_429_then_success(self, sleep):
        client = Auth0Client('test.auth0.com', 'mock', request_interval=0)
        client._request_once = Mock(side_effect=[(429, {}, {'Retry-After': '3'}), (201, {'id': 'org_a'}, {})])
        self.assertEqual(client.request('POST', '/organizations', {'name': 'a'})[0], 201)
        self.assertEqual(client._request_once.call_count, 2)
        sleep.assert_any_call(3.0)

    @patch('create_organizations.time.sleep')
    def test_retry_limit(self, sleep):
        client = Auth0Client('test.auth0.com', 'mock', request_interval=0, max_retries=2)
        client._request_once = Mock(return_value=(429, {}, {}))
        self.assertEqual(client.request('GET', '/organizations/name/a')[0], 429)
        self.assertEqual(client._request_once.call_count, 3)

    @patch('create_organizations.time.sleep')
    def test_no_retry_for_401(self, sleep):
        client = Auth0Client('test.auth0.com', 'mock')
        client._request_once = Mock(return_value=(401, {}, {}))
        self.assertEqual(client.request('GET', '/organizations/name/a')[0], 401)
        self.assertEqual(client._request_once.call_count, 1)

    @patch('create_organizations.time.sleep')
    @patch('create_organizations.time.monotonic', return_value=100)
    def test_request_pacing(self, clock, sleep):
        client = Auth0Client('test.auth0.com', 'mock')
        client._request_once = Mock(return_value=(200, {}, {}))
        client.request('GET', '/one')
        client.request('GET', '/two')
        sleep.assert_called_once_with(1.0)

    @patch('create_organizations.time.sleep')
    def test_long_retry_after_stops(self, sleep):
        client = Auth0Client('test.auth0.com', 'mock')
        client._request_once = Mock(return_value=(429, {}, {'Retry-After': '120'}))
        with self.assertRaisesRegex(RuntimeError, 'wait and rerun'):
            client.request('POST', '/organizations', {'name': 'a'})
        self.assertEqual(client._request_once.call_count, 1)


if __name__ == '__main__':
    unittest.main()

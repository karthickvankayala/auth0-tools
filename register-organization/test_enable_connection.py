import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from enable_organization_connection import enable_all, CurlClient


class ConnectionTests(unittest.TestCase):
    def test_add_and_skip(self):
        client = Mock()
        client.request.side_effect = [(200, {'id': 'org_a'}), (200, {'id': 'org_b'}),
                                      (404, {}), (201, {}), (200, {})]
        enable_all(['a', 'b'], client, 'con_test')
        writes = [call for call in client.request.call_args_list if call.args[0] in ('POST', 'PATCH')]
        self.assertEqual(len(writes), 1)
        self.assertEqual(writes[0].args[2], {'connection_id': 'con_test', 'assign_membership_on_login': False, 'is_signup_enabled': False})

    def test_missing_org_prevents_writes(self):
        client = Mock()
        client.request.side_effect = [(200, {'id': 'org_a'}), (404, {})]
        with self.assertRaises(RuntimeError):
            enable_all(['a', 'missing'], client, 'con_test')
        self.assertTrue(all(c.args[0] == 'GET' for c in client.request.call_args_list))

    def test_update_existing(self):
        client = Mock()
        client.request.side_effect = [(200, {'id': 'org_a'}), (200, {}), (200, {})]
        enable_all(['a'], client, 'con_test', True, True, True)
        client.request.assert_called_with('PATCH', '/organizations/org_a/enabled_connections/con_test',
                                          {'assign_membership_on_login': True, 'is_signup_enabled': True})

    @patch('enable_organization_connection.subprocess.run')
    def test_curl_transport(self, run):
        def fake(command, **kwargs):
            self.assertNotIn('secret-token', ' '.join(command))
            self.assertEqual(json.loads(kwargs['input']), {'connection_id': 'con_test'})
            Path(command[command.index('--output') + 1]).write_text('{}')
            Path(command[command.index('--dump-header') + 1]).write_text('HTTP/2 429\r\nRetry-After: 2\r\n\r\n')
            return subprocess.CompletedProcess(command, 0, '429', '')
        run.side_effect = fake
        client = CurlClient('example.auth0.com', 'secret-token')
        status, data, headers = client._request_once('POST', '/organizations/org_a/enabled_connections', {'connection_id': 'con_test'})
        self.assertEqual(status, 429)
        self.assertEqual(headers.get('Retry-After'), '2')


if __name__ == '__main__':
    unittest.main()

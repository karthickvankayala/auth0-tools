import unittest
from unittest.mock import Mock
from fetch_organizations import fetch_all


class FetchTests(unittest.TestCase):
    def test_pages(self):
        client = Mock()
        client.request.side_effect = [
            (200, {'organizations': [{'id': 'org_a'}], 'next': 'cursor'}),
            (200, {'organizations': [{'id': 'org_b'}]})]
        self.assertEqual(len(fetch_all(client)), 2)
        self.assertIn('from=cursor', client.request.call_args.args[1])

    def test_failed_page_stops_sync(self):
        client = Mock()
        client.request.side_effect = [
            (200, {'organizations': [{'id': 'org_a'}], 'next': 'cursor'}),
            (403, {'message': 'Forbidden'})]
        with self.assertRaisesRegex(ValueError, 'HTTP 403'):
            fetch_all(client)

    def test_repeated_cursor_fails(self):
        client = Mock()
        client.request.return_value = (200, {'organizations': [], 'next': 'same'})
        with self.assertRaises(ValueError):
            fetch_all(client)

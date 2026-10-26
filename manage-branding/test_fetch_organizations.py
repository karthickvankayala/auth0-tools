import copy
import unittest
from unittest.mock import Mock
from fetch_organizations import fetch_all, merge
from build_template import ROOT, compile_template


class FetchTests(unittest.TestCase):
    def test_pages(self):
        client = Mock()
        client.request.side_effect = [
            (200, {'organizations': [{'id': 'org_a'}], 'next': 'cursor'}),
            (200, {'organizations': [{'id': 'org_b'}]})]
        self.assertEqual(len(fetch_all(client)), 2)
        self.assertIn('from=cursor', client.request.call_args.args[1])

    def test_preserves_branding_and_metadata_does_not_enter_html(self):
        config = {'defaults': {'field_spacing': 16}, 'organizations': {
            'org_a': {'widget_color': '#123456'}, 'org_retained': {'form_logo': None}}}
        original = copy.deepcopy(config)
        result = merge(config, [{'id': 'org_a', 'name': 'acme', 'display_name': 'Acme'},
                                {'id': 'org_b', 'name': 'other'}])
        self.assertEqual(config, original)
        self.assertEqual(result['defaults'], original['defaults'])
        self.assertEqual(result['organizations']['org_a']['widget_color'], '#123456')
        self.assertIn('org_retained', result['organizations'])
        self.assertEqual(result['organizations']['org_b']['display_name'], '')
        html = compile_template(result, (ROOT / 'universal_login.template.html').read_text())
        self.assertNotIn('brand_name', html)
        self.assertNotIn('brand_display_name', html)

    def test_repeated_cursor_fails(self):
        client = Mock()
        client.request.return_value = (200, {'organizations': [], 'next': 'same'})
        with self.assertRaises(ValueError):
            fetch_all(client)

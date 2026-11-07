import copy
import unittest
from unittest.mock import patch, Mock
from manage_environment import resolve, environment, get_client
from build_template import ROOT, compile_template, UniqueLoader
import yaml


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.shared = {'defaults': {'field_spacing': 16}, 'organizations': {
            'acme': {'widget_color': '#123456', 'display_name': 'Acme'}}}
        self.inventory = {'domain': 'dev.auth0.com', 'organizations': {
            'acme': {'id': 'org_dev', 'display_name': 'Acme Dev'}}}

    def test_environment_ids_and_overrides(self):
        original = copy.deepcopy(self.shared)
        resolved, _ = resolve(self.shared, self.inventory, {'organizations': {'acme': {'widget_color': '#654321'}}}, 'dev.auth0.com')
        self.assertEqual(resolved['organizations']['org_dev']['widget_color'], '#654321')
        self.assertEqual(resolved['organizations']['org_dev']['display_name'], 'Acme Dev')
        self.assertEqual(self.shared, original)

    def test_wrong_tenant_and_missing_organizations(self):
        with self.assertRaises(ValueError):
            resolve(self.shared, self.inventory, {}, 'prod.auth0.com')
        self.inventory['organizations'] = {'other': {'id': 'org_other'}}
        with self.assertRaises(ValueError):
            resolve(self.shared, self.inventory, {}, 'dev.auth0.com')
        result, missing = resolve(self.shared, self.inventory, {}, 'dev.auth0.com', True)
        self.assertEqual(missing, ['acme'])
        self.assertIn('org_other', result['organizations'])

    def test_duplicate_ids(self):
        self.inventory['organizations']['other'] = {'id': 'org_dev'}
        with self.assertRaises(ValueError):
            resolve(self.shared, self.inventory, {}, 'dev.auth0.com')

    def test_250_organizations_two_environments(self):
        shared = {'defaults': {}, 'organizations': {f'company{i}': {'widget_color': '#123456'} for i in range(250)}}
        template = (ROOT / 'universal_login.template.html').read_text()
        for env in ('dev', 'prod'):
            inventory = {'domain': env + '.auth0.com', 'organizations': {
                name: {'id': f'org_{env}{i}'} for i, name in enumerate(shared['organizations'])}}
            resolved, missing = resolve(shared, inventory, {}, inventory['domain'])
            html = compile_template(resolved, template)
            self.assertEqual(len(resolved['organizations']), 250)
            self.assertFalse(missing)
            self.assertIn(f'org_{env}249', html)
            self.assertNotIn('org_' + ('prod' if env == 'dev' else 'dev'), html)

    def test_shared_branding_builds_for_real_environment_inventories(self):
        shared = yaml.load((ROOT / 'branding.shared.yaml').read_text(), Loader=UniqueLoader)
        original = copy.deepcopy(shared)
        template = (ROOT / 'universal_login.template.html').read_text()
        for name in ('dev', 'prod'):
            inventory = yaml.load((ROOT / 'environments' / name / 'organizations.yaml').read_text(), Loader=UniqueLoader)
            overrides = yaml.load((ROOT / 'environments' / name / 'overrides.yaml').read_text(), Loader=UniqueLoader)
            with self.subTest(environment=name):
                resolved, missing = resolve(shared, inventory, overrides, inventory['domain'])
                self.assertFalse(missing)
                self.assertEqual(set(resolved['organizations']),
                                 {org['id'] for org in inventory['organizations'].values()})
                html = compile_template(resolved, template)
                self.assertNotIn('brand_display_name', html)
                self.assertLessEqual(len(html.encode()), 102400)
        self.assertEqual(shared, original)

    @patch.dict('os.environ', {'AUTH0_MANAGEMENT_TOKEN': 'stale', 'AUTH0_CLIENT_SECRET': 'wrong'}, clear=True)
    @patch('manage_environment.build_opener')
    def test_token_uses_selected_domain_and_credentials(self, opener):
        response = Mock()
        response.read.return_value = b'{"access_token":"test-token"}'
        opener.return_value.open.return_value.__enter__.return_value = response
        client = get_client('dev', {'AUTH0_CLIENT_ID': 'selected-id', 'AUTH0_CLIENT_SECRET': 'selected-secret'}, 'dev.auth0.com')
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, 'https://dev.auth0.com/oauth/token')
        self.assertIn(b'selected-secret', request.data)
        self.assertNotIn(b'wrong', request.data)
        self.assertEqual(client.base, 'https://dev.auth0.com/api/v2')

    @patch('pathlib.Path.read_text')
    def test_prod_placeholder_rejected(self, read_text):
        read_text.side_effect = [
            '{"tenant_config": "../../auth0-config/environments/prod.json"}',
            '{"AUTH0_DOMAIN": "REPLACE_WITH_PROD_DOMAIN"}',
        ]
        with self.assertRaises(ValueError):
            environment('prod')

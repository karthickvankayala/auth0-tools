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

    def test_shared_branding_preserves_unmodified_legacy_fields(self):
        legacy = yaml.load((ROOT / 'branding.yaml').read_text(), Loader=UniqueLoader)
        shared = yaml.load((ROOT / 'branding.shared.yaml').read_text(), Loader=UniqueLoader)
        inventory = {'domain': 'legacy.auth0.com', 'organizations': {
            v['name']: {'id': k, 'display_name': v.get('display_name', '')} for k, v in legacy['organizations'].items()}}
        resolved, _ = resolve(shared, inventory, {}, inventory['domain'])
        changed = set('atmd aygv bdsw ciig ckvg coli cqve fpga geop kjki mkfb mmhn odkf ohvf plip ppgr reji ryqb svkt tnrn uevo xpby'.split())
        buttons = {'ciig', 'ckvg', 'cqve', 'geop', 'ppgr', 'ryqb', 'svkt', 'uevo', 'xpby'}
        self.assertEqual(resolved['defaults'], legacy['defaults'])
        self.assertEqual(set(resolved['organizations']), set(legacy['organizations']))
        for org_id, original in legacy['organizations'].items():
            actual = dict(resolved['organizations'][org_id])
            updated_logos = {
                'bnrv': 'https://www.employeeserve.com.au/Content/Issuers/BNRV/issuerlogo.svg',
                'zmfd': 'https://www.employeeserve.com.au/Content/Issuers/ZMFD/mob-logo.png',
            }
            if original['name'] in updated_logos:
                self.assertEqual(actual.pop('form_logo'), updated_logos[original['name']])
                if 'form_logo' in original:
                    actual['form_logo'] = original['form_logo']
            if original['name'] in changed:
                self.assertEqual(actual.pop('widget_text_color'), '#000000')
                self.assertEqual(actual['widget_color'], '#ffffff')
                actual['widget_color'] = original.get('widget_color')
                if 'widget_color' not in original:
                    actual.pop('widget_color')
                if original['name'] in buttons:
                    actual.pop('button_color', None)
                    if 'button_color' in original:
                        actual['button_color'] = original['button_color']
            self.assertEqual(actual, original)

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

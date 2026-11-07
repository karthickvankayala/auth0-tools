import copy
import unittest
import yaml
from build_template import ROOT, UniqueLoader, compile_template
from manage_environment import resolve


class BrandingBuildTests(unittest.TestCase):
    def setUp(self):
        shared = yaml.load((ROOT / 'branding.shared.yaml').read_text(), Loader=UniqueLoader)
        inventory = yaml.load((ROOT / 'environments/dev/organizations.yaml').read_text(), Loader=UniqueLoader)
        self.config, _ = resolve(shared, inventory, {}, inventory['domain'])
        self.template = (ROOT / 'universal_login.template.html').read_text()

    def test_defaults_and_multiple_organizations(self):
        self.config['organizations']['org_Second123'] = {'widget_color': '#112233', 'form_logo': None}
        output = compile_template(self.config, self.template)
        self.assertLess(output.index('brand_checkable_color = "#2e1963"'), output.index('case organization.id'))
        self.assertIn('{% when "org_Second123" %}', output)
        self.assertIn('{% assign brand_form_logo = nil %}', output)
        self.assertEqual(output.count('{%- auth0:head -%}'), 1)
        self.assertEqual(output.count('{%- auth0:widget -%}'), 1)
        self.assertIn('.af-button:not(.af-resendButton)', output)
        self.assertIn('.af-choiceFieldOption-checkable', output)

    def test_invalid_values(self):
        for key, value in [('button_color', '#FFFFF'), ('field_spacing', -1),
                           ('form_logo', 'javascript:alert(1)'),
                           ('form_logo', 'https://example.com/";</style>'),
                           ('form_logo', 'https://example.com/{{bad}}'), ('unknown_field', '#FFFFFF')]:
            with self.subTest(key=key, value=value):
                config = copy.deepcopy(self.config)
                config['defaults'][key] = value
                with self.assertRaises(ValueError):
                    compile_template(config, self.template)

    def test_widget_text_and_alpha_button_color(self):
        self.config['organizations']['org_TestAlpha'] = {
            'widget_color': '#ffffff', 'widget_text_color': '#000000',
            'button_color': '#000000bf', 'button_text_color': '#ffffff'}
        output = compile_template(self.config, self.template)
        self.assertIn('brand_widget_text_color = "#000000"', output)
        self.assertIn('brand_button_color = "#000000bf"', output)
        self.assertIn('--text-default-color: {{ brand_widget_text_color }}', output)
        self.assertIn('body._widget-auto-layout main header h1,', output)
        self.assertIn('body._widget-auto-layout main header p,', output)
        self.assertIn('--input-text-color: {{ brand_widget_text_color }}', output)
        self.assertIn('-webkit-text-fill-color: {{ brand_widget_text_color }}', output)
        self.assertIn('main .ulp-authenticator-selector-text', output)
        self.assertIn('input:not([type="submit"]):not([type="button"])', output)
        self.assertIn('--button-font-color: {{ brand_button_text_color }}', output)
        self.config['organizations']['org_TestAlpha']['button_color'] = '#000000bf; color:red'
        with self.assertRaises(ValueError):
            compile_template(self.config, self.template)

    def test_secondary_controls_do_not_inherit_primary_button_text(self):
        root_styles = self.template.split(':root {', 1)[1].split('      }', 1)[0]
        self.assertNotIn('--button-font-color', root_styles)
        self.assertIn('main a,', self.template)
        self.assertIn('main button:not([name="action"][value="default"])', self.template)
        self.assertIn('main .ulp-authenticator-selector-label', self.template)
        self.assertIn('main button[name="action"][value="default"]', self.template)
        self.assertIn('--link-color: {{ brand_widget_text_color }}', self.template)

    def test_otp_helper_text_uses_widget_text_colour(self):
        self.assertIn('--font-default-color: {{ brand_widget_text_color }} !important', self.template)
        self.assertIn('--font-light-color: {{ brand_widget_text_color }} !important', self.template)
        self.assertIn('body._widget-auto-layout main p,', self.template)
        self.assertIn('body._widget-auto-layout main p span,', self.template)
        self.assertIn('body._widget-auto-layout main small,', self.template)
        self.assertIn('main button[name="action"][value="default"] *', self.template)

    def test_duplicate_yaml(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            yaml.load('organizations:\n  org_abc: {}\n  org_abc: {}\n', Loader=UniqueLoader)

    def test_widget_requires_color(self):
        self.config['defaults']['checkable_color'] = 'widget'
        with self.assertRaises(ValueError):
            compile_template(self.config, self.template)

    def test_bad_org_id(self):
        self.config['organizations']['wrong-id'] = {}
        with self.assertRaises(ValueError):
            compile_template(self.config, self.template)

    def test_size_limit(self):
        with self.assertRaisesRegex(ValueError, 'limit'):
            compile_template(self.config, self.template + ' ' * 102400)


if __name__ == '__main__':
    unittest.main()

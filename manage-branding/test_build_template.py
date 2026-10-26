import copy
import unittest
import yaml
from build_template import ROOT, UniqueLoader, compile_template


class BrandingBuildTests(unittest.TestCase):
    def setUp(self):
        self.config = yaml.load((ROOT / 'branding.yaml').read_text(), Loader=UniqueLoader)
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

#!/usr/bin/env python3
"""Validate branding YAML and generate deployable Auth0 Liquid HTML locally."""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

try:
    import yaml
except ImportError:
    sys.exit('Install dependencies: python3 -m pip install -r requirements.txt')

ROOT = Path(__file__).resolve().parent
FIELDS = ('background_image', 'form_logo', 'widget_color', 'widget_text_color', 'button_color',
          'button_text_color', 'resend_text_color', 'checkable_color',
          'checkable_background', 'field_spacing')


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise ValueError('YAML keys must be strings')
        if key in result:
            raise ValueError(f'Duplicate YAML key: {key}')
        result[key] = loader.construct_object(value_node)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def validate_values(values):
    if not isinstance(values, dict) or set(values) - set(FIELDS):
        raise ValueError('Branding must be a mapping containing only documented fields')
    for key, value in values.items():
        if value is None:
            continue
        if key == 'field_spacing':
            if type(value) is not int or not 0 <= value <= 128:
                raise ValueError('field_spacing must be an integer from 0 to 128')
        elif key in ('background_image', 'form_logo'):
            if not isinstance(value, str):
                raise ValueError(f'{key} must be an HTTPS URL')
            url = urlsplit(value)
            if (url.scheme != 'https' or not url.hostname or url.username or url.password
                    or re.search(r'''[\s"'<>\\{}()]''', value)):
                raise ValueError(f'{key} must be an HTTPS URL without CSS/Liquid delimiters')
        elif key == 'checkable_color' and value == 'widget':
            continue
        elif not isinstance(value, str) or not re.fullmatch(
                r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?' if key == 'button_color'
                else r'#[0-9a-fA-F]{6}', value):
            raise ValueError(f'{key} must be a quoted six-digit hex color (button_color also accepts eight digits)')


def assignments(values):
    lines = []
    for key, value in values.items():
        literal = 'nil' if value is None else str(value) if type(value) is int else '"' + value + '"'
        lines.append('{% assign brand_' + key + ' = ' + literal + ' %}')
    return '\n'.join(lines)


def compile_template(config, template):
    if not isinstance(config, dict) or set(config) != {'defaults', 'organizations'}:
        raise ValueError('YAML requires exactly defaults and organizations mappings')
    validate_values(config['defaults'])
    defaults = {key: config['defaults'].get(key) for key in FIELDS}
    organizations = config['organizations']
    if not isinstance(organizations, dict):
        raise ValueError('organizations must be a mapping keyed by organization ID')
    if defaults['checkable_color'] == 'widget' and not defaults['widget_color']:
        raise ValueError('Defaults: checkable_color widget requires widget_color')
    blocks = [assignments(defaults), '{% case organization.id %}']
    for org_id, overrides in sorted(organizations.items()):
        if not re.fullmatch(r'org_[A-Za-z0-9]+', org_id):
            raise ValueError(f'Invalid organization ID: {org_id}')
        if not isinstance(overrides, dict):
            raise ValueError(f'{org_id}: organization must be a mapping')
        for label in ('name', 'display_name'):
            if label in overrides and not isinstance(overrides[label], str):
                raise ValueError(f'{org_id}: {label} must be a string')
        overrides = {key: value for key, value in overrides.items() if key not in ('name', 'display_name')}
        validate_values(overrides)
        merged = {**defaults, **overrides}
        if merged['checkable_color'] == 'widget' and not merged['widget_color']:
            raise ValueError(f'{org_id}: checkable_color widget requires widget_color')
        if not overrides:
            continue
        blocks.extend(['{% when "' + org_id + '" %}', assignments(overrides)])
    blocks.append('{% endcase %}')
    if template.count('<!-- BRANDING_ASSIGNMENTS -->') != 1:
        raise ValueError('Source template must contain one BRANDING_ASSIGNMENTS marker')
    output = template.replace('<!-- BRANDING_ASSIGNMENTS -->', '\n'.join(blocks))
    if output.count('{%- auth0:head -%}') != 1 or output.count('{%- auth0:widget -%}') < 1:
        raise ValueError('Required Auth0 tags are missing or duplicated')
    if len(output.encode('utf-8')) > 102400:
        raise ValueError('Generated template exceeds the 102400-byte build limit')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'branding.yaml')
    parser.add_argument('--template', type=Path, default=ROOT / 'universal_login.template.html')
    parser.add_argument('--output', type=Path, default=ROOT / 'universal_login.html')
    args = parser.parse_args()
    try:
        config = yaml.load(args.config.read_text(), Loader=UniqueLoader)
        output = compile_template(config, args.template.read_text())
        args.output.write_text(output)
    except (ValueError, OSError, yaml.YAMLError) as error:
        sys.exit(f'Build failed: {error}')
    print(f'Built {args.output.name}: {len(config["organizations"])} organizations, {len(output.encode())} bytes')


if __name__ == '__main__':
    main()

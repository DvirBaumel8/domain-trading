"""CR-dist-3 acceptance 7: the registry manifests validate and agree with the tools the server declares."""
from __future__ import annotations

import json
import re
import tomllib
import unittest

from tests import ROOT

from looped_kite_mcp import config, tools
from looped_kite_mcp.server import Server

REG = ROOT / 'registry'
TYPES = {'object': dict, 'array': list, 'string': str, 'boolean': bool, 'integer': int, 'number': (int, float), 'null': type(None)}


def validate(inst, schema, root, path='$') -> list[str]:
    """A small JSON Schema (draft-07) checker for the keywords the vendored server schema uses."""
    if '$ref' in schema:
        node = root
        for part in schema['$ref'].lstrip('#/').split('/'):
            node = node[part]
        return validate(inst, node, root, path)
    errs = []
    t = schema.get('type')
    if t and not (isinstance(inst, TYPES[t]) and not (t in ('integer', 'number') and isinstance(inst, bool))):
        return [f'{path}: expected {t}']
    if 'enum' in schema and inst not in schema['enum']:
        errs.append(f'{path}: not in enum')
    if 'const' in schema and inst != schema['const']:
        errs.append(f'{path}: not const')
    if isinstance(inst, str):
        if len(inst) > schema.get('maxLength', 10**9) or len(inst) < schema.get('minLength', 0):
            errs.append(f'{path}: length')
        if 'pattern' in schema and not re.search(schema['pattern'], inst):
            errs.append(f'{path}: pattern')
    if isinstance(inst, dict):
        props = schema.get('properties', {})
        errs += [f'{path}.{k}: required' for k in schema.get('required', []) if k not in inst]
        for k, v in inst.items():
            if k in props:
                errs += validate(v, props[k], root, f'{path}.{k}')
            elif schema.get('additionalProperties') is False:
                errs.append(f'{path}.{k}: not allowed')
            elif isinstance(schema.get('additionalProperties'), dict):
                errs += validate(v, schema['additionalProperties'], root, f'{path}.{k}')
    if isinstance(inst, list) and 'items' in schema:
        for i, v in enumerate(inst):
            errs += validate(v, schema['items'], root, f'{path}[{i}]')
    for sub in schema.get('allOf', []):
        errs += validate(inst, sub, root, path)
    if 'anyOf' in schema and all(validate(inst, s, root, path) for s in schema['anyOf']):
        errs.append(f'{path}: matches no anyOf branch')
    if 'not' in schema and not validate(inst, schema['not'], root, path):
        errs.append(f'{path}: matches not')
    return errs


def mini_yaml(text: str) -> dict:
    """Block mappings, `{}`, scalars and `|-` block scalars: enough for smithery.yaml, no dependency."""
    root, stack, lines, i = {}, [(-1, None)], text.splitlines(), 0
    stack[0] = (-1, root)
    while i < len(lines):
        raw = lines[i]
        i += 1
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        ind = len(raw) - len(raw.lstrip())
        key, _, val = raw.strip().partition(':')
        val = val.strip()
        while stack[-1][0] >= ind:
            stack.pop()
        parent = stack[-1][1]
        if val in ('|', '|-'):
            block = []
            while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > ind):
                block.append(lines[i].strip())
                i += 1
            parent[key] = '\n'.join(block)
        elif val == '':
            parent[key] = {}
            stack.append((ind, parent[key]))
        else:
            parent[key] = {} if val == '{}' else val.strip('\'"')
    return root


class Registry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server_json = json.loads((REG / 'server.json').read_text(encoding='utf-8'))
        cls.schema = json.loads((REG / 'server.schema.json').read_text(encoding='utf-8'))
        cls.declared = Server(net=object(), limiter=object(), ai_enabled=False).tools.values()
        cls.pyproject = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']

    def test_server_json_validates(self):
        self.assertEqual(validate(self.server_json, self.schema, self.schema), [])
        defs = self.schema['definitions']
        self.assertLessEqual(set(self.server_json), set(defs['ServerDetail']['properties']))
        for p in self.server_json['packages']:
            self.assertLessEqual(set(p), set(defs['Package']['properties']))
        self.assertEqual(self.server_json['$schema'], 'https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json')

    def test_validator_catches_errors(self):
        bad = dict(self.server_json, name='no-slash', description='x' * 101)
        bad.pop('version')
        self.assertEqual(len(validate(bad, self.schema, self.schema)), 3)

    def test_names_versions_and_ownership_line(self):
        sj, pkg = self.server_json, self.server_json['packages'][0]
        self.assertTrue(sj['name'].startswith('io.github.'))
        self.assertEqual((pkg['registryType'], pkg['registryBaseUrl'], pkg['transport']), ('pypi', 'https://pypi.org', {'type': 'stdio'}))
        self.assertEqual(pkg['identifier'], self.pyproject['name'])
        self.assertEqual(pkg['identifier'], config.NAME)
        self.assertEqual({sj['version'], pkg['version'], self.pyproject['version']}, {config.VERSION})
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertIn(f'<!-- mcp-name: {sj["name"]} -->', readme)

    def test_tool_lists_equal_the_declared_tools(self):
        declared = [{'name': t.NAME, 'description': t.DESCRIPTION, 'readOnlyHint': True} for t in self.declared]
        self.assertEqual(self.server_json['_meta']['io.modelcontextprotocol.registry/publisher-provided']['tools'], declared)
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^\| `(check_\w+)` \|', readme, re.M), [t.NAME for t in self.declared])
        self.assertNotIn('check_ai_visibility', json.dumps(self.server_json))
        for t in tools.ALL:
            self.assertTrue(t.DESCRIPTION and len(t.DESCRIPTION) <= 300)

    def test_smithery_yaml(self):
        y = mini_yaml((REG / 'smithery.yaml').read_text(encoding='utf-8'))
        sc = y['startCommand']
        self.assertEqual(sc['type'], 'stdio')
        self.assertEqual(sc['configSchema'], {'type': 'object', 'properties': {}})
        self.assertRegex(sc['commandFunction'], r"^\(config\) => \(\{ command: 'uvx', args: \['" + config.NAME + r"'\]")
        self.assertEqual(set(y), {'startCommand'})          # no tool list to drift: Smithery reads tools/list

    def test_glama_json(self):
        g = json.loads((REG / 'glama.json').read_text(encoding='utf-8'))
        self.assertEqual(set(g), {'$schema', 'maintainers'})
        self.assertEqual(g['$schema'], 'https://glama.ai/mcp/schemas/server.json')
        self.assertTrue(g['maintainers'] and all(isinstance(m, str) and m for m in g['maintainers']))
        self.assertEqual(self.server_json['repository']['url'].split('/')[3], g['maintainers'][0])


if __name__ == '__main__':
    unittest.main()

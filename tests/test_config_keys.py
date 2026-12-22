"""config-keys: a section or key in the config that no check or fixer
declares as read is a REVIEW finding, with the closest declared name as a
hint; a section named after a plugin that declares nothing is skipped; a
`[caps]` value of the form `section.key` counts as a read. The guard test
holds every `cfg.section(...)` read in factcheck and the plugins this
repo loads to the declarations."""
import ast
import pathlib
import tomllib
import unittest

from factcheck import registry
from factcheck.checks import config_keys
from factcheck.config import Config

REPO = pathlib.Path(__file__).resolve().parent.parent

# The [siblings] and [plugins] sections of a consumer's config
# (nixos-configs factcheck.toml), copied as written.
CONSUMER = '''
[siblings]
suffix = "-for-agents"
required-words = 1000
budget = 0.5
fold-heading = "Quick facts"

[plugins]
bundled = ["contents", "dates", "siblings"]
'''


def run(text):
    cfg = Config(REPO, tomllib.loads(text))
    return config_keys.check_config_keys(REPO, cfg)


class ConfigKeys(unittest.TestCase):
    def test_consumer_config_is_clean(self):
        self.assertEqual(run(CONSUMER), [])

    def test_misspelled_key_is_found_with_a_hint(self):
        findings = run(CONSUMER.replace('budget = 0.5', 'budgte = 0.5'))
        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0].review)
        self.assertIn('[siblings] budgte', findings[0].message)
        self.assertIn('did you mean budget?', findings[0].message)

    def test_unknown_section_is_found_with_a_hint(self):
        findings = run(CONSUMER + '\n[recipe]\njustfile = ".justfile"\n')
        self.assertEqual(len(findings), 1)
        self.assertIn('[recipe] is not a section', findings[0].message)
        self.assertIn('did you mean recipes?', findings[0].message)

    def test_pattern_keys_match(self):
        self.assertEqual(run('[counts]\nnixos-counter = "n"\n'
                             '[scopes]\ndocs = ["*.md"]\n'
                             'docs-exclude = ["x.md"]\n'), [])

    def test_array_of_tables_keys_are_compared(self):
        findings = run('[[review-age]]\npattern = "x"\n'
                       '[[review-age]]\npatern = "y"\n')
        self.assertEqual([finding.message.split(' is ')[0]
                          for finding in findings], ['[review-age] patern'])

    def test_cap_reference_counts_as_a_read(self):
        self.assertEqual(run('[wiki]\nbudget = 300\n'
                             '[caps]\n"wiki/*.md" = "wiki.budget"\n'), [])
        self.assertEqual(len(run('[wiki]\nbudget = 300\n')), 1)

    def test_section_of_an_undeclared_plugin_is_skipped(self):
        def undeclared(root, cfg):
            return []
        undeclared.__qualname__ = 'undeclared_for_config_keys_test'
        registry.check('config-keys-test-plugin')(undeclared)
        self.addCleanup(registry.CHECKS.pop, 'config-keys-test-plugin')
        self.assertEqual(run('[config-keys-test-plugin]\nanything = 1\n'),
                         [])

    def test_declaring_plugin_gets_its_keys_checked(self):
        def declaring(root, cfg):
            return []
        declaring.__qualname__ = 'declaring_for_config_keys_test'
        registry.check('config-keys-test-declared',
                       reads={'config-keys-test-declared': ('src',)})(
            declaring)
        self.addCleanup(registry.CHECKS.pop, 'config-keys-test-declared')
        findings = run('[config-keys-test-declared]\nsrc = "a"\nsrcs = "b"\n')
        self.assertEqual(len(findings), 1)
        self.assertIn('srcs', findings[0].message)


def section_reads(tree):
    """(section, key) pairs a module reads: `cfg.section('S')` gives
    (S, None); `.get('k')`, `['k']` and `'k' in` on that call, or on a
    name assigned from it in the same function, give (S, k)."""
    def section_of(node, names):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == 'section' and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            return node.args[0].value
        if isinstance(node, ast.Name):
            return names.get(node.id)
        return None

    def literal(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        return None

    pairs = set()
    scopes = [node for node in ast.walk(tree)
              if isinstance(node, (ast.FunctionDef, ast.Module))]
    for scope in scopes:
        names = {}
        for node in ast.walk(scope):
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)):
                section = section_of(node.value, {})
                if section:
                    names[node.targets[0].id] = section
        for node in ast.walk(scope):
            section = section_of(node, {})
            if section:
                pairs.add((section, None))
            key = owner = None
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == 'get' and node.args):
                owner, key = node.func.value, literal(node.args[0])
            elif isinstance(node, ast.Subscript):
                owner, key = node.value, literal(node.slice)
            elif (isinstance(node, ast.Compare) and len(node.ops) == 1
                  and isinstance(node.ops[0], (ast.In, ast.NotIn))):
                owner, key = node.comparators[0], literal(node.left)
            section = section_of(owner, names) if owner is not None else None
            if section and key:
                pairs.add((section, key))
    return pairs


class Declarations(unittest.TestCase):
    """Every config read in factcheck and in the plugins this repo's
    config loads is one that `reads=` (or config_keys.CORE) declares, so
    the check cannot report a key that a check does read."""

    def test_reads_are_found(self):
        tree = ast.parse("def f(cfg):\n"
                         "    s = cfg.section('a')\n"
                         "    s.get('b'); s['c']; 'd' in s\n"
                         "    cfg.section('e').get('f')\n")
        self.assertEqual(section_reads(tree), {
            ('a', None), ('a', 'b'), ('a', 'c'), ('a', 'd'),
            ('e', None), ('e', 'f')})

    def test_every_read_is_declared(self):
        from factcheck import plugins
        cfg = Config(REPO, tomllib.loads(
            (REPO / '.agents/factcheck').read_text()))
        plugins.load(cfg)
        known, _ = config_keys.declared()
        sources = sorted((REPO / 'factcheck').rglob('*.py')) + [
            REPO / rel for rel in cfg.section('plugins')['load']]
        missing = []
        for path in sources:
            tree = ast.parse(path.read_text(), str(path))
            for section, key in sorted(section_reads(tree),
                                       key=lambda pair: (pair[0],
                                                         pair[1] or '')):
                patterns = known.get(section)
                if patterns is None or (key is not None and not any(
                        config_keys.fnmatchcase(key, pattern)
                        for pattern in patterns)):
                    missing.append(f"{path.relative_to(REPO)}: "
                                   f"[{section}] {key or ''}")
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()

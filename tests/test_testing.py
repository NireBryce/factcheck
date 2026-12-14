"""factcheck.testing, the public helpers for testing a check: run_check
on a built-in and on a plugin the config loads, result validation, an
unknown name, a Config passed directly, and the git-env stripper."""
import pathlib
import tempfile

from factcheck import registry
from factcheck.testing import (
    Tree, make_config, run_check, strip_inherited_git_env)

PLUGIN = '''from factcheck.findings import Finding
from factcheck.registry import check


@check('testing-fixture-plugin')
def check_fixture(root, cfg):
    return [Finding('FIXTURE', 'x.md', 'from the plugin')]
'''

NONE_PLUGIN = '''from factcheck.registry import check


@check('testing-fixture-returns-none')
def check_none(root, cfg):
    pass
'''


BUNDLED = {'plugins': {'bundled': ['contents']}}


class RunCheck(Tree):
    def tearDown(self):
        # Plugins loaded here register into the process-wide registry;
        # drop them so later tests see only what they load themselves.
        for name in ('testing-fixture-plugin',
                     'testing-fixture-returns-none'):
            registry.CHECKS.pop(name, None)

    def test_built_in_check(self):
        self.write('docs/page.md', '# P\n\n[gone](missing.md)\n')
        found = run_check('links', self.root)
        self.assertEqual([item.tag for item in found], ['BROKEN LINK'])

    def test_bundled_check_runs_only_when_the_config_turns_it_on(self):
        self.write('docs/page.md', '# P\n\n## A\n\n## B\n')
        with self.assertRaisesRegex(KeyError, 'bundled'):
            run_check('contents', self.root)
        found = run_check('contents', self.root, BUNDLED)
        self.assertEqual([item.tag for item in found], ['MISSING CONTENTS'])

    def test_config_dict_is_used(self):
        self.write('docs/page.md', '# P\n\n## A\n\n## B\n')
        found = run_check('contents', self.root,
                          {'contents': {'exempt': [r'docs/']}, **BUNDLED})
        self.assertEqual(found, [])

    def test_config_object_is_used_as_is(self):
        self.write('docs/page.md', '# P\n\n## A\n\n## B\n')
        cfg = make_config(self.root,
                          {'contents': {'exempt': [r'docs/']}, **BUNDLED})
        self.assertEqual(run_check('contents', self.root, cfg), [])

    def test_plugin_listed_in_the_config_is_loaded_and_run(self):
        self.write('plugins/fixture.py', PLUGIN)
        found = run_check('testing-fixture-plugin', self.root,
                          {'plugins': {'load': ['plugins/fixture.py']}})
        self.assertEqual([(item.tag, item.message) for item in found],
                         [('FIXTURE', 'from the plugin')])

    def test_absolute_plugin_path_loads_from_outside_the_tree(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        plugin = pathlib.Path(outside.name) / 'fixture.py'
        plugin.write_text(PLUGIN)
        found = run_check('testing-fixture-plugin', self.root,
                          {'plugins': {'load': [str(plugin)]}})
        self.assertEqual([item.tag for item in found], ['FIXTURE'])

    def test_bad_result_fails_as_the_cli_would(self):
        self.write('plugins/none.py', NONE_PLUGIN)
        with self.assertRaisesRegex(Exception, 'must return a list'):
            run_check('testing-fixture-returns-none', self.root,
                      {'plugins': {'load': ['plugins/none.py']}})

    def test_unknown_check_names_what_is_registered(self):
        with self.assertRaisesRegex(KeyError, 'no check named'):
            run_check('no-such-check', self.root)


class StripGitEnv(Tree):
    def test_repo_local_variables_are_removed(self):
        environ = {'GIT_DIR': '/x', 'GIT_CONFIG_KEY_0': 'a', 'HOME': '/h'}
        removed = strip_inherited_git_env(environ)
        self.assertEqual(environ, {'HOME': '/h'})
        self.assertEqual(set(removed), {'GIT_DIR', 'GIT_CONFIG_KEY_0'})

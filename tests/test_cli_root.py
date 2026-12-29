"""The repository root `check` is given (issue 8): a file or a missing
path is a usage error, and a directory outside git is reported for each
check that needs git, without a traceback and with exit status 2."""
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from factcheck import cli, registry
from factcheck.checks.config_keys import builtin_sections


def run(*argv):
    out = io.StringIO()
    return cli.main(list(argv), out=out), out.getvalue()


class CheckRoot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'page.md').write_text('# p\n')
        # Keep git from finding an enclosing repo or a hook's GIT_DIR.
        env = {key: os.environ.pop(key) for key in list(os.environ)
               if key.startswith('GIT_')}
        self.addCleanup(os.environ.update, env)
        os.environ['GIT_CEILING_DIRECTORIES'] = str(self.root.parent)
        self.addCleanup(os.environ.pop, 'GIT_CEILING_DIRECTORIES', None)

    def test_a_page_as_the_root_is_a_usage_error(self):
        rc, out = run('check', str(self.root / 'page.md'))
        self.assertEqual(rc, 2)
        self.assertIn('not a directory', out)
        self.assertIn('--root', out)

    def test_a_missing_root_is_a_usage_error(self):
        rc, out = run('--root', str(self.root / 'nope'), 'check')
        self.assertEqual(rc, 2)
        self.assertIn('not a directory', out)

    def test_a_flag_without_its_value_is_a_usage_error(self):
        for flag in ('--root', '--config'):
            rc, out = run('check', flag)
            self.assertEqual(rc, 2, flag)
            self.assertIn(f'{flag} needs a value', out)

    def test_a_config_path_that_names_no_file_is_a_usage_error(self):
        rc, out = run('--root', str(self.root), '--config',
                      str(self.root / 'nope.toml'), 'check')
        self.assertEqual(rc, 2)
        self.assertIn('nope.toml: no such file', out)
        self.assertNotIn('no findings', out)

    def test_a_config_that_is_not_toml_is_a_usage_error(self):
        (self.root / 'factcheck.toml').write_text('[scopes\n')
        rc, out = run('--root', str(self.root), 'check')
        self.assertEqual(rc, 2)
        self.assertIn('factcheck.toml: not valid TOML', out)

    def test_a_section_that_is_not_a_table_is_a_usage_error(self):
        config = self.root / 'factcheck.toml'
        sections = builtin_sections()
        self.assertLessEqual({'scopes', 'plugins', 'checks', 'portals',
                              'fix-refs', 'lessons', 'pins'}, sections)
        for section in sorted(sections):
            shown = f'[[{section}]]' if section in ('mirrors', 'pins') \
                else f'[{section}]'
            for value in ('3', '0', '"x"', 'true'):
                config.write_text(f'{section} = {value}\n')
                rc, out = run('--root', str(self.root), 'check')
                self.assertEqual(rc, 2, out)
                self.assertIn('factcheck.toml: ', out)
                self.assertIn(f'under a {shown} line', out)

    def test_an_array_of_tables_where_a_table_belongs_is_a_usage_error(self):
        config = self.root / 'factcheck.toml'
        config.write_text('[[counts]]\nnoun = "hosts"\n')
        rc, out = run('--root', str(self.root), 'check')
        self.assertEqual(rc, 2)
        self.assertIn('counts is not a table; write its settings under a '
                      '[counts] line', out)

    def test_a_wrong_section_is_named_as_the_config_may_have_it(self):
        (self.root / 'factcheck.toml').write_text('blocks = 3\n')
        for args in (('check',), ('fix-portals', 'a.md'), ('pin-show',),
                     ('no-such-command',), ('no-such-command', '--help')):
            rc, out = run('--root', str(self.root), *args)
            self.assertEqual(rc, 2, args)
            self.assertIn('portals (once called blocks) is not a table', out)

    def test_a_section_that_no_builtin_reads_can_hold_anything(self):
        (self.root / 'factcheck.toml').write_text(
            'title = "x"\n[[mine]]\nname = "y"\n')
        rc, out = run('--root', str(self.root), 'config-keys')
        self.assertEqual(rc, 0, out)
        self.assertIn('[title] is not a section', out)

    def test_a_page_that_is_not_utf8_names_the_file_and_fails(self):
        (self.root / 'latin1.md').write_bytes('caf\xe9\n'.encode('latin-1'))
        rc, out = run('--root', str(self.root), 'conflicts')
        self.assertEqual(rc, 2)
        self.assertIn('conflicts: could not run -- latin1.md is not UTF-8 '
                      'text', out)
        self.assertNotIn('Traceback', out)
        self.assertNotIn('no findings', out)

    def test_a_plugin_reading_a_non_utf8_file_fails_without_traceback(self):
        saved = dict(registry.CHECKS)

        def restore_checks():
            registry.CHECKS.clear()
            registry.CHECKS.update(saved)

        self.addCleanup(restore_checks)
        (self.root / 'latin1.md').write_bytes('caf\xe9\n'.encode('latin-1'))
        (self.root / 'plugin.py').write_text(
            'from factcheck.registry import check\n'
            '\n'
            "@check('reads-latin1')\n"
            'def reads_latin1(root, cfg):\n'
            "    (root / 'latin1.md').read_text(encoding='utf-8')\n"
            '    return []\n')
        (self.root / 'factcheck.toml').write_text(
            '[plugins]\nload = ["plugin.py"]\n')
        rc, out = run('--root', str(self.root), 'reads-latin1')
        self.assertEqual(rc, 2)
        self.assertIn('reads-latin1: could not run -- a file it read is not '
                      'UTF-8 text', out)
        self.assertNotIn('Traceback', out)

    def test_outside_git_each_git_check_says_so_and_the_run_fails(self):
        rc, out = run('check', str(self.root))
        self.assertEqual(rc, 2)
        self.assertRegex(out, r'(?m)^[a-z-]+: skipped -- .* is not inside a git checkout')
        self.assertIn('not inside a git checkout', out)
        self.assertIn('could not run without a git checkout', out)
        self.assertNotIn('no findings', out)
        self.assertNotIn('only REVIEW', out)

    def test_inside_git_the_same_tree_runs(self):
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        rc, out = run('rules', str(self.root))
        self.assertEqual(rc, 0, out)
        self.assertNotIn('skipped', out)


if __name__ == '__main__':
    unittest.main()

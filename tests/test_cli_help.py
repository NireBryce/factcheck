"""`--help` for each command, and the answer to a command name from the
nixos-configs script (issue 9)."""
import io
import unittest

from factcheck import cli
from factcheck.testing import Tree


def run(*argv):
    out = io.StringIO()
    return cli.main(list(argv), out=out), out.getvalue()


class Help(unittest.TestCase):
    def test_old_gen_contents_names_its_replacement(self):
        for argv in (['gen-contents'], ['gen-contents', 'wiki/page.md']):
            rc, out = run(*argv)
            self.assertEqual(rc, 2)
            self.assertIn('fix-contents <page.md...>', out)
            self.assertNotIn('unexpected argument', out)

    def test_fixer_help_is_its_own_usage_and_summary(self):
        rc, out = run('fix-contents', '--help')
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith('usage: factcheck fix-contents <file.md>'))
        self.assertIn('Contents block', out)
        rc, out = run('fix-refs', '-h')
        self.assertTrue(out.startswith('usage: factcheck fix-refs apply|dry-run'))
        self.assertIn('fix-refs: rewrite references', out)

    def test_check_help_uses_the_module_introduction(self):
        rc, out = run('links', '--help')
        self.assertEqual(rc, 0)
        self.assertIn('links [repo-root]', out)
        self.assertIn('links: every relative markdown link', out)

    def test_check_help_is_its_own_text(self):
        rc, out = run('check', '--help')
        self.assertEqual(rc, 0)
        self.assertTrue(
            out.startswith('usage: factcheck [global options] check'))
        self.assertIn('run every check the config turns on', out)
        self.assertNotIn('commands:', out)  # not the general usage block

    def test_checks_help_is_its_own_text(self):
        rc, out = run('checks', '--help')
        self.assertEqual(rc, 0)
        self.assertTrue(
            out.startswith('usage: factcheck [global options] checks'))
        self.assertIn('naming the fixers', out)
        self.assertNotIn('commands:', out)  # not the general usage block

    def test_flag_position_does_not_matter(self):
        self.assertEqual(run('--help', 'links'), run('links', '--help'))

    def test_bare_help_and_unknown_command(self):
        rc, out = run('--help')
        self.assertEqual(rc, 0)
        self.assertIn('<command> --help', out)
        self.assertEqual(run('nope', '--help')[0], 2)


PLUGIN = """\
\"\"\"help-plugin-check: a check a plugin registers, for the help test.\"\"\"
from factcheck.registry import check


@check('help-plugin-check')
def check_help_plugin(root, cfg):
    return []
"""


class PluginHelp(Tree):
    def setUp(self):
        super().setUp()
        self.write('plugins/mine.py', PLUGIN)
        self.write('.agents/factcheck', '[plugins]\nload = ["plugins/mine.py"]\n')

    def test_plugin_check_help_uses_the_module_introduction(self):
        rc, out = run('--root', str(self.root), 'help-plugin-check', '--help')
        self.assertEqual(rc, 0, out)
        self.assertIn('help-plugin-check [repo-root]', out)
        self.assertIn('help-plugin-check: a check a plugin registers', out)

    def test_name_no_plugin_registers_is_still_unknown(self):
        rc, out = run('--root', str(self.root), 'no-such-check', '--help')
        self.assertEqual(rc, 2)
        self.assertIn("unknown command 'no-such-check'", out)

    def test_broken_config_is_reported(self):
        self.write('.agents/factcheck', '[plugins\n')
        rc, out = run('--root', str(self.root), 'other-plugin-check', '--help')
        self.assertEqual(rc, 2)
        self.assertIn('not valid TOML', out)


if __name__ == '__main__':
    unittest.main()

"""The CLI's fixer dispatch: a fixer's arguments are its files, never the
repo root, so config loads from the root a check would use."""
import io
import os
import tempfile
import unittest
from pathlib import Path

from factcheck import cli, fixers, registry


class FixerRoot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / '.agents').mkdir()
        (self.root / '.agents/factcheck').write_text('[probe]\nseen = true\n')
        (self.root / 'page.md').write_text('# p\n')
        self.seen = {}

        def probe(root, cfg, files):
            self.seen.update(root=root, cfg=cfg.section('probe'), files=files)
            return 3
        fixers.FIXERS['probe-fixer'] = probe
        self.addCleanup(fixers.FIXERS.pop, 'probe-fixer')
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)

    def test_first_file_is_not_taken_as_the_root(self):
        rc = cli.main(['probe-fixer', 'page.md'], out=io.StringIO())
        self.assertEqual(self.seen['root'], self.root)
        self.assertEqual(self.seen['cfg'], {'seen': True})
        self.assertEqual(self.seen['files'], ['page.md'])
        self.assertEqual(rc, 3)

    def test_root_flag_still_wins(self):
        other = self.root / 'sub'
        other.mkdir()
        cli.main(['--root', str(other), 'probe-fixer', 'page.md'],
                 out=io.StringIO())
        self.assertEqual(self.seen['root'], other)



PLUGIN = """
from factcheck.fixers import fixer
from factcheck.registry import check

@fixer('plugin-fixer')
def plugin_fixer(root, cfg, files):
    (root / 'ran.txt').write_text(' '.join(files))
    return 4

@check('plugin-check')
def plugin_check(root, cfg):
    return []
"""


class PluginFixer(unittest.TestCase):
    """A fixer a plugin registers runs from the command line, with its
    arguments as files and the config from the current directory."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        (self.root / '.agents').mkdir()
        (self.root / 'plugins').mkdir()
        (self.root / 'plugins/fixdemo.py').write_text(PLUGIN)
        (self.root / '.agents/factcheck').write_text(
            '[plugins]\nload = ["plugins/fixdemo.py"]\n')
        (self.root / 'page.md').write_text('# p\n')
        for name in ('plugin-fixer',):
            self.addCleanup(fixers.FIXERS.pop, name, None)
        self.addCleanup(registry.CHECKS.pop, 'plugin-check', None)
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)

    def test_plugin_fixer_runs_on_its_files(self):
        rc = cli.main(['plugin-fixer', 'page.md'], out=io.StringIO())
        self.assertEqual(rc, 4)
        self.assertEqual((self.root / 'ran.txt').read_text(), 'page.md')

    def test_plugin_check_beside_a_fixer_still_runs(self):
        # The plugin loads once for the run, so its fixer is not
        # registered a second time.
        cli.main(['plugin-fixer', 'page.md'], out=io.StringIO())
        out = io.StringIO()
        rc = cli.main(['plugin-check'], out=out)
        self.assertEqual(rc, 0, out.getvalue())
        self.assertIn('no findings', out.getvalue())


class PluginCheckRoot(unittest.TestCase):
    """A check a plugin registers takes the repository root as its
    argument, as a built-in check does. Each test runs from a directory
    that is not the repository."""

    PLUGIN = '''
from factcheck.findings import Finding
from factcheck.fixers import fixer
from factcheck.registry import check

@check('root-check')
def root_check(root, cfg):
    return [Finding('ROOT', 'page.md', str(root))]

@fixer('root-fixer')
def root_fixer(root, cfg, files):
    (root / 'ran.txt').write_text(' '.join(files))
'''

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'repo'
        self.outside = Path(tmp.name).resolve() / 'outside'
        self.outside.mkdir()
        (self.root / '.agents').mkdir(parents=True)
        (self.root / 'rootdemo.py').write_text(self.PLUGIN)
        (self.root / '.agents/factcheck').write_text(
            '[plugins]\nload = ["rootdemo.py"]\n')
        self.addCleanup(registry.CHECKS.pop, 'root-check', None)
        self.addCleanup(fixers.FIXERS.pop, 'root-fixer', None)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.outside)

    def run_cli(self, *argv):
        out = io.StringIO()
        return cli.main([str(word) for word in argv], out=out), out.getvalue()

    def test_a_directory_argument_is_the_root(self):
        code, out = self.run_cli('root-check', self.root)
        self.assertEqual(code, 1, out)
        self.assertIn(f'ROOT  page.md: {self.root}', out)

    def test_a_relative_directory_argument_is_the_root(self):
        code, out = self.run_cli('root-check', '../repo')
        self.assertEqual(code, 1, out)

    def test_the_root_flag_wins_over_the_argument(self):
        code, out = self.run_cli('root-check', self.outside,
                                 '--root', self.root)
        self.assertEqual(code, 1, out)
        self.assertIn(f'ROOT  page.md: {self.root}', out)

    def test_a_command_the_root_does_not_register_is_refused(self):
        code, out = self.run_cli('no-such-check', self.root)
        self.assertEqual(code, 2)
        self.assertIn("unexpected argument", out)

    def test_a_directory_is_not_the_root_of_a_plugin_fixer(self):
        code, out = self.run_cli('root-fixer', self.root)
        self.assertEqual(code, 2)
        self.assertIn("unexpected argument", out)
        self.assertEqual(list(self.outside.iterdir()), [])
        self.assertFalse((self.root / 'ran.txt').exists())


if __name__ == '__main__':
    unittest.main()

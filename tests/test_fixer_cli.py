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

if __name__ == '__main__':
    unittest.main()

"""plugins/readme_checks_table.py and the fix-generated fixer: the README
checks table follows the registry. A new check gets a row whose
hand-written cells start empty and fail until filled; a removed check's
row goes, and the write run reports the hand text it carried."""
import importlib.util
import io
import pathlib
import tempfile
import unittest
from contextlib import redirect_stdout

from factcheck import fixers, genregions, registry
from factcheck.checks import generated
from factcheck.config import Config

PLUGIN = (pathlib.Path(__file__).resolve().parent.parent / 'plugins'
          / 'readme_checks_table.py')
TABLE = ('<!-- generated:checks-table -->\n'
         '| check | what it checks | settings it reads |\n|---|---|---|\n'
         '| `alpha` | alpha prose | `[alpha]` |\n'
         '| `gone` | gone prose | `[gone]` |\n'
         '<!-- /generated -->\n')
BUNDLED_TABLE = ('<!-- generated:bundled-table -->\n'
                 '| check | what it checks | settings it reads |\n'
                 '|---|---|---|\n'
                 '<!-- /generated -->\n')


class ReadmeRegion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        for reg in (registry.CHECKS, genregions.REGIONS, fixers.FIXERS):
            saved = dict(reg)
            self.addCleanup(reg.update, saved)
            self.addCleanup(reg.clear)
            reg.clear()
        registry.check('alpha')(lambda root, cfg: [])
        registry.check('beta')(lambda root, cfg: [])
        spec = importlib.util.spec_from_file_location('readme_plugin', PLUGIN)
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
        self.readme = self.root / 'README.md'
        self.readme.write_text('# R\n\n' + TABLE + '\n' + BUNDLED_TABLE)
        self.cfg = Config(self.root, {'scopes': {'pages': ['README.md']}})

    def fix(self):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = generated.fix_generated(self.root, self.cfg, [str(self.readme)])
        return rc, out.getvalue()

    def test_plugin_registered_check_gets_no_row(self):
        def plugin_check(root, cfg):
            return []
        plugin_check.__module__ = 'factcheck_plugin_local'
        registry.check('local')(plugin_check)
        self.fix()
        self.assertNotIn('`local`', self.readme.read_text())
        self.assertIn('`beta`', self.readme.read_text())

    def test_bundled_check_gets_a_row_in_the_bundled_table_only(self):
        def bundled_check(root, cfg):
            return []
        bundled_check.__module__ = 'factcheck.bundled.fixture'
        registry.check('opt-in')(bundled_check)
        self.fix()
        core, bundled = self.readme.read_text().split('generated:bundled-table')
        self.assertNotIn('`opt-in`', core)
        self.assertIn('| [`opt-in`](#opt-in) |  |  |', bundled)

    def test_stale_until_regenerated(self):
        tags = [f.tag for f in generated.check_generated(self.root, self.cfg)]
        self.assertIn('STALE GENERATED', tags)

    def test_new_check_row_is_empty_and_fails_removed_row_reported(self):
        rc, out = self.fix()
        self.assertEqual(rc, 1)
        self.assertIn("row 'beta' has no what it checks", out)
        self.assertIn("dropped  README.md: region 'checks-table' row "
                      "'`gone`'", out)
        text = self.readme.read_text()
        # The name cell links to the check's subsection, and an old row
        # with an unlinked name keeps its hand-written cells.
        self.assertIn('| [`alpha`](#alpha) | alpha prose | `[alpha]` |', text)
        self.assertIn('| [`beta`](#beta) |  |  |', text)
        self.assertNotIn('gone', text)

    def test_filled_in_is_clean_and_idempotent(self):
        self.fix()
        self.readme.write_text(self.readme.read_text().replace(
            '| [`beta`](#beta) |  |  |', '| [`beta`](#beta) | beta prose | none |'))
        self.assertEqual(self.fix(), (0, ''))
        self.assertEqual(generated.check_generated(self.root, self.cfg), [])

    def test_missing_or_outside_page_is_a_usage_error(self):
        import tempfile as tf
        with tf.TemporaryDirectory() as other:
            outside = pathlib.Path(other) / 'README.md'
            outside.write_text('x\n')
            for arg in (str(outside), str(self.root / 'nope.md')):
                out = io.StringIO()
                with redirect_stdout(out):
                    rc = generated.fix_generated(self.root, self.cfg, [arg])
                self.assertEqual(rc, 2, out.getvalue())


if __name__ == '__main__':
    unittest.main()

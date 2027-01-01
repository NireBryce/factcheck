"""The generated-region engine: region syntax, stale regions, hand-written
cells kept per row, broken, duplicate and missing regions, markers
inside fenced code, and the fixer's dry-run mode."""
import contextlib
import io
import unittest

from .helpers import Tree

from factcheck import cli, genregions
from factcheck.checks import generated

REGION_DEF = genregions.Region(
    'test-table', 'wiki/table.md', 'the units/ directory',
    ['Unit', 'Note', 'Role'], 'Unit', ['Role'],
    lambda root: [(f'unit-{letter}', {'Unit': f'`unit-{letter}`', 'Note': 'x'})
                  for letter in 'ab'])

MARKER = REGION_DEF.marker()  # the test's pages must carry the real note


def region_text(table):
    return f'{MARKER}\n\n{table.rstrip()}\n\n<!-- /generated -->'


class GenRegions(Tree):
    def setUp(self):
        super().setUp()
        genregions.REGIONS['test-table'] = REGION_DEF
        self.addCleanup(genregions.REGIONS.pop, 'test-table')
        self.write('units/a', '')

    def findings(self, data=None):
        return generated.check_generated(self.root, self.cfg(data))

    def region_page(self, table, page='wiki/table.md'):
        self.write(page, f'# T\n\n{region_text(table)}\n\n## After\n')

    TABLE = ('| Unit | Note | Role |\n|---|---|---|\n'
             '| `unit-a` | x | does a |\n| `unit-b` | x | does b |\n')

    def test_current_region_passes(self):
        self.region_page(self.TABLE)
        self.assertEqual(self.findings(), [])

    def test_stale_region(self):
        self.region_page(self.TABLE.replace('x | does a', 'OLD | does a'))
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['STALE GENERATED'])

    def test_hand_column_carried_per_row(self):
        self.region_page(self.TABLE.replace('| does a |', '|  |'))
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['EMPTY HAND CELL'])
        self.assertIn("'unit-a'", findings[0].message)

    def test_unknown_region(self):
        # Written directly: nesting a foreign region inside region_text's
        # wrapper would just make the outer region malformed.
        self.write('wiki/table.md',
                   '# T\n\n<!-- generated:nope -- from nothing -->\n\n'
                   '| A |\n|---|\n| b |\n\n<!-- /generated -->\n')
        # The unregistered name is flagged, and the real region is nowhere
        # on its home page.
        self.assertEqual(sorted(finding.tag for finding in self.findings()),
                         ['MISSING REGION', 'UNKNOWN REGION'])

    def test_broken_region_markers(self):
        # A start marker with no end: written directly, since region_text
        # would add the well-formed wrapper this test is about to break.
        self.write('wiki/table.md',
                   '# T\n\n<!-- generated:test-table -- from x -->\n\ntext\n')
        self.assertEqual(sorted(finding.tag for finding in self.findings()),
                         ['BROKEN REGION', 'MISSING REGION'])

    def test_missing_region_on_its_home_page(self):
        self.write('wiki/other.md', '# O\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['MISSING REGION'])
        self.assertIn('wiki/table.md', findings[0].path)

    def test_marker_in_fence_is_not_a_region(self):
        self.write('wiki/table.md',
                   '# T\n\n````md\n'
                   '<!-- generated:test-table -- from x -->\n'
                   '````\n')
        self.assertEqual([finding.tag for finding in self.findings()],
                         ['MISSING REGION'])

    def test_unescaped_pipe_in_a_hand_cell_is_a_gen_error(self):
        self.region_page(self.TABLE.replace('does a', 'does a | and more'))
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings], ['GEN ERROR'])
        self.assertIn('4 cells, the header has 3', findings[0].message)
        self.assertIn('`\\|`', findings[0].message)

    def test_a_write_run_leaves_a_malformed_table_untouched(self):
        self.region_page(self.TABLE.replace('does a', 'does a | and more'))
        page = self.root / 'wiki/table.md'
        before = page.read_text()
        findings, _ = genregions.run(self.root, [page], write=True)
        self.assertEqual([finding.tag for finding in findings], ['GEN ERROR'])
        self.assertEqual(page.read_text(), before)

    def test_escaped_pipe_stays_one_cell_and_survives_a_write(self):
        table = self.TABLE.replace('does a', 'does a \\| and more')
        self.region_page(table)
        self.assertEqual(self.findings(), [])
        page = self.root / 'wiki/table.md'
        genregions.run(self.root, [page], write=True)
        self.assertIn('does a \\| and more', page.read_text())

    def test_write_rewrites_and_reports_dropped_rows(self):
        self.region_page(
            self.TABLE
            + '| `unit-gone` | x | precious |\n')
        page = self.root / 'wiki/table.md'
        findings, notes = genregions.run(self.root, [page], write=True)
        self.assertEqual(findings, [])
        self.assertTrue(any('precious' in note for note in notes))
        text = page.read_text()
        self.assertIn('does a', text)       # carried to the matching row
        self.assertIn('precious', str(notes))
        self.assertNotIn('unit-gone', text)

    def test_dry_run_shows_the_rewrite_and_writes_nothing(self):
        self.region_page(
            self.TABLE
            + '| `unit-gone` | x | precious |\n')
        page = self.root / 'wiki/table.md'
        before = page.read_text()
        findings, notes = genregions.run(self.root, [page], write=True,
                                         dry_run=True)
        self.assertEqual(findings, [])
        self.assertTrue(any(note.startswith('would update  wiki/table.md')
                            for note in notes), notes)
        self.assertTrue(any(note.startswith('would drop  wiki/table.md')
                            and 'precious' in note for note in notes), notes)
        # The last note is the stale region's new text, so a reader sees
        # which hand cells would carry over before anything is written.
        shown_text = notes[-1]
        self.assertIn('| `unit-a` | x | does a |', shown_text)
        self.assertNotIn('unit-gone', shown_text)
        self.assertEqual(page.read_text(), before)
        genregions.run(self.root, [page], write=True)
        self.assertIn('| `unit-a` | x | does a |', page.read_text())
        self.assertNotIn('unit-gone', page.read_text())

    def test_fix_generated_dry_run_word_writes_nothing(self):
        self.region_page(self.TABLE.replace('x | does a', 'OLD | does a'))
        page = self.root / 'wiki/table.md'
        before = page.read_text()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = cli.main(['--root', str(self.root), 'fix-generated',
                               'dry-run', str(page)])
        self.assertEqual(status, 0, out.getvalue())
        self.assertIn('would update  wiki/table.md', out.getvalue())
        self.assertIn('| `unit-a` | x | does a |', out.getvalue())
        self.assertEqual(page.read_text(), before)

    def test_fix_generated_refuses_a_late_dry_run_word(self):
        self.region_page(self.TABLE.replace('x | does a', 'OLD | does a'))
        page = self.root / 'wiki/table.md'
        before = page.read_text()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = generated.fix_generated(
                self.root, None, [str(page), 'dry-run'])
        self.assertEqual(status, 2)
        self.assertIn('usage:', out.getvalue())
        self.assertEqual(page.read_text(), before)

    def test_fix_generated_dry_run_word_needs_a_page_after_it(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = cli.main(['--root', str(self.root), 'fix-generated',
                               'dry-run'])
        self.assertEqual(status, 2)
        self.assertIn('usage: factcheck fix-generated [dry-run]',
                      out.getvalue())

    def test_row_id_with_a_dot_keeps_its_hand_cells(self):
        scripts = genregions.Region(
            'scripts-table', 'README.md', 'the files under scripts/',
            ['Script', 'What it does'], 'Script', ['What it does'],
            lambda root: [('build.sh', {'Script': '`scripts/build.sh`'})])
        genregions.REGIONS['scripts-table'] = scripts
        self.addCleanup(genregions.REGIONS.pop, 'scripts-table')
        self.write('README.md', f'# R\n\n{scripts.marker()}\n\n'
                   '| Script | What it does |\n|---|---|\n'
                   '| `scripts/build.sh` | builds the site |\n\n'
                   '<!-- /generated -->\n')
        page = self.root / 'README.md'
        _, notes = genregions.run(self.root, [page], write=True)
        self.assertEqual(notes, [])
        self.assertIn('| `scripts/build.sh` | builds the site |',
                      page.read_text())

    def test_same_key_tokens(self):
        self.assertTrue(genregions._same_key('build.sh', '`scripts/build.sh`'))
        self.assertTrue(genregions._same_key('unit-a', '[`unit-a`](a.md)'))
        self.assertTrue(genregions._same_key('foo', 'see foo.md'))
        self.assertTrue(genregions._same_key('end', 'at the end.'))
        self.assertFalse(genregions._same_key('build.sh', '`build.shx`'))



def _rows_a(root):
    return []


def _rows_b(root):
    return []


class RegisterTwice(unittest.TestCase):
    """A plugin loaded again replaces its region; a second plugin that
    takes a name already registered is an error."""

    def setUp(self):
        self.addCleanup(genregions.REGIONS.pop, 'twice', None)

    def region(self, rows_fn):
        return genregions.Region('twice', 'p.md', 'a test', ['K'], 'K', [],
                                 rows_fn)

    def test_same_function_replaces(self):
        genregions.register(self.region(_rows_a))
        newer = genregions.register(self.region(_rows_a))
        self.assertIs(genregions.REGIONS['twice'], newer)

    def test_different_function_is_an_error(self):
        genregions.register(self.region(_rows_a))
        with self.assertRaisesRegex(AssertionError, 'registered twice'):
            genregions.register(self.region(_rows_b))

if __name__ == '__main__':
    unittest.main()

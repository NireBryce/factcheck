"""mirrors: a target region that drifts from its source is a hard finding,
`fix-mirrors` copies the source over it, and malformed tables and
unresolvable regions are findings of their own. The fixtures are based on a
real use of the check: AGENTS.md's "Write plainly" section, with its own
block markers, copied into a wiki page."""
import contextlib
import io

from .helpers import Tree

from factcheck.checks import mirrors as mirrors_check

AGENTS = """# AGENTS.md

## Conventions

<!-- block:write-plainly -->
**Write plainly.** This applies to everything you write here.
- Lead with the instruction or fact, then give the reason in one sentence.
- Show a command with its expected output instead of describing it.
<!-- /block:write-plainly -->

**Kaomoji and emoji go in the transcript only.**
"""

GUIDE = """# Writing style guide

## Plain writing

<!-- block:write-plainly -- copied from AGENTS.md; edit it there -->

**Write plainly.** This applies to everything you write here.
- Lead with the instruction or fact, then give the reason in one sentence.
- Show a command with its expected output instead of describing it.

<!-- /block:write-plainly -->

## Read-through
"""

MIRROR = {'id': 'write-plainly',
          'source': {'file': 'AGENTS.md', 'portal': 'write-plainly'},
          'target': {'file': 'wiki/guide.md', 'portal': 'write-plainly'}}


class Mirrors(Tree):
    def setUp(self):
        super().setUp()
        self.write('AGENTS.md', AGENTS)
        self.write('wiki/guide.md', GUIDE)

    def check(self, mirrors=(MIRROR,)):
        return mirrors_check.check_mirrors(
            self.root, self.cfg({'mirrors': list(mirrors)}))

    def fix(self, *ids, mirrors=(MIRROR,)):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = mirrors_check.fix_mirrors(
                self.root, self.cfg({'mirrors': list(mirrors)}), list(ids))
        return status, out.getvalue()

    def test_vacuous_without_mirrors(self):
        self.assertEqual(mirrors_check.check_mirrors(self.root, self.cfg()),
                         [])

    def test_matching_regions_are_clean(self):
        # The guide's copy has blank lines inside its markers and the
        # source has none. The check ignores blank lines at the edges.
        self.assertEqual(self.check(), [])

    def test_source_edit_without_the_copy_is_drift(self):
        self.write('AGENTS.md', AGENTS.replace(
            'in one sentence.', 'in one short sentence.'))
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings], ['MIRROR DRIFT'])
        self.assertEqual(findings[0].path, 'wiki/guide.md')
        self.assertIn('region line 2 column 67', findings[0].message)
        # The two lines share a long prefix; the message shows where they
        # part, not the prefix.
        self.assertIn("'...reason in one short sentence.'", findings[0].message)
        self.assertIn("'...reason in one sentence.'", findings[0].message)
        self.assertIn('fix-mirrors write-plainly', findings[0].message)

    def test_fix_copies_the_source_and_the_check_is_clean_after(self):
        self.write('AGENTS.md', AGENTS.replace(
            'in one sentence.', 'in one short sentence.'))
        status, out = self.fix('write-plainly')
        self.assertEqual(status, 0)
        self.assertIn('updated  wiki/guide.md', out)
        guide = (self.root / 'wiki/guide.md').read_text()
        self.assertIn('in one short sentence.', guide)
        # The marker lines and the text around the portal are untouched.
        self.assertIn('copied from AGENTS.md; edit it there -->', guide)
        self.assertTrue(guide.endswith('## Read-through\n'))
        self.assertEqual(self.check(), [])

    def test_dry_run_prints_the_copy_and_writes_nothing(self):
        self.write('AGENTS.md', AGENTS.replace(
            'in one sentence.', 'in one short sentence.'))
        before = (self.root / 'wiki/guide.md').read_text()
        status, out = self.fix('dry-run', 'write-plainly')
        self.assertEqual(status, 0)
        self.assertIn('would update  wiki/guide.md', out)
        self.assertNotIn('updated  wiki/guide.md', out)
        self.assertEqual((self.root / 'wiki/guide.md').read_text(), before)
        status, out = self.fix('write-plainly')
        self.assertEqual(status, 0)
        self.assertIn('updated  wiki/guide.md', out)
        self.assertIn('in one short sentence.',
                      (self.root / 'wiki/guide.md').read_text())

    def test_dry_run_after_an_id_writes_nothing(self):
        self.write('AGENTS.md', AGENTS.replace(
            'in one sentence.', 'in one short sentence.'))
        before = (self.root / 'wiki/guide.md').read_text()
        status, out = self.fix('write-plainly', 'dry-run')
        self.assertEqual(status, 2)
        self.assertIn('usage:', out)
        self.assertEqual((self.root / 'wiki/guide.md').read_text(), before)

    def test_dry_run_previews_a_mirror_of_a_mirror(self):
        self.write('AGENTS.md', AGENTS.replace(
            'in one sentence.', 'in one short sentence.'))
        self.write('copy.md', (self.root / 'wiki/guide.md').read_text())
        second = {'id': 'second',
                  'source': {'file': 'wiki/guide.md', 'portal': 'write-plainly'},
                  'target': {'file': 'copy.md', 'portal': 'write-plainly'}}
        status, out = self.fix('dry-run', 'all', mirrors=[MIRROR, second])
        self.assertEqual(status, 0)
        self.assertIn('would update  copy.md', out)
        self.assertIn('in one short sentence.', out)
        self.assertNotIn('short', (self.root / 'copy.md').read_text())

    def test_dry_run_needs_an_id_after_the_word(self):
        status, out = self.fix('dry-run')
        self.assertEqual(status, 2)
        self.assertIn('usage: factcheck fix-mirrors [dry-run]', out)

    def test_fix_fills_an_empty_target_portal_with_blank_edges(self):
        self.write('wiki/guide.md',
                   '# G\n\n<!-- block:write-plainly -->\n'
                   '<!-- /block:write-plainly -->\n')
        status, _ = self.fix('all')
        self.assertEqual(status, 0)
        guide = (self.root / 'wiki/guide.md').read_text()
        self.assertIn('-->\n\n**Write plainly.**', guide)
        self.assertIn('describing it.\n\n<!-- /block', guide)
        self.assertEqual(self.check(), [])

    def test_fix_with_unknown_id_exits_1(self):
        status, out = self.fix('nope')
        self.assertEqual(status, 1)
        self.assertIn("no mirror 'nope'", out)

    def test_other_selectors_work_as_sides(self):
        mirror = {'id': 'conv',
                  'source': {'file': 'AGENTS.md', 'portal': 'write-plainly'},
                  'target': {'file': 'wiki/guide.md',
                             'start': '**Write plainly.**',
                             'end': 'describing it.'}}
        self.assertEqual(self.check([mirror]), [])

    def test_unresolved_side_is_a_finding_naming_the_side(self):
        self.write('wiki/guide.md', '# G\n')
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings], ['UNRESOLVED MIRROR'])
        self.assertIn("'write-plainly' target", findings[0].message)

    def test_side_that_is_not_utf8_is_a_finding(self):
        (self.root / 'wiki/guide.md').write_bytes(
            GUIDE.encode('utf-8') + b'caf\xe9\n')
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings],
                         ['UNRESOLVED MIRROR'])
        self.assertIn('not UTF-8 text', findings[0].message)

    def test_broken_markers_are_a_finding(self):
        self.write('wiki/guide.md', GUIDE.replace(
            '<!-- /block:write-plainly -->\n', ''))
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings], ['UNRESOLVED MIRROR'])
        self.assertIn('no end marker', findings[0].message)

    def test_malformed_tables(self):
        cases = [
            {'id': 'x', 'source': {'file': 'AGENTS.md', 'portal': 'a'}},
            {'id': 'x', 'source': {'file': 'AGENTS.md'},
             'target': {'file': 'wiki/guide.md', 'portal': 'a'}},
            {'id': 'all', 'source': {'file': 'AGENTS.md', 'portal': 'a'},
             'target': {'file': 'wiki/guide.md', 'portal': 'a'}},
            {'id': 'dry-run',
             'source': {'file': 'AGENTS.md', 'portal': 'a'},
             'target': {'file': 'wiki/guide.md', 'portal': 'a'}},
            {'id': 'x', 'extra': 1},
        ]
        for entry in cases:
            with self.subTest(entry=entry):
                findings = self.check([entry])
                self.assertEqual([finding.tag for finding in findings], ['BAD MIRROR'])
        findings = mirrors_check.check_mirrors(
            self.root, self.cfg({'mirrors': {'id': 'x'}}))
        self.assertEqual([finding.tag for finding in findings], ['BAD MIRROR'])
        self.assertEqual(self.check([MIRROR, MIRROR])[0].tag, 'BAD MIRROR')

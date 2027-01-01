"""portals: a document's portal that differs from its
library file is a hard finding, `fix-portals` rewrites it, an unused
library file is a REVIEW, and broken markers and bad bindings are
findings of their own. The fixtures are based on a real use of the check:
one rule passage shared by AGENTS.md and a wiki page."""
import contextlib
import io
from unittest import mock

from .helpers import Tree

from factcheck.checks import portals as portals_check

RULE = """**Write plainly.** This applies to everything you write here.
- Lead with the instruction or fact, then give the reason in one sentence.
"""

AGENTS = """# AGENTS.md

<!-- block:write-plainly -->
**Write plainly.** This applies to everything you write here.
- Lead with the instruction or fact, then give the reason in one sentence.
<!-- /block:write-plainly -->

**Kaomoji and emoji go in the transcript only.**
"""

GUIDE = """# Writing style guide

## Plain writing

<!-- block:write-plainly -- from docs/blocks/write-plainly.md -->

**Write plainly.** This applies to everything you write here.
- Lead with the instruction or fact, then give the reason in one sentence.

<!-- /block:write-plainly -->

<!-- block:local-only -->
Not in the library, so not this check's.
<!-- /block:local-only -->
"""

CONFIG = {'portals': {'dir': 'docs/blocks'}}


class PortalsCase(Tree):
    def setUp(self):
        super().setUp()
        self.write('docs/blocks/write-plainly.md', RULE)
        self.write('AGENTS.md', AGENTS)
        self.write('wiki/guide.md', GUIDE)

    def check(self, config=CONFIG):
        return portals_check.check_portals(self.root, self.cfg(config))

    def fix(self, *files):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = portals_check.fix_portals(
                self.root, self.cfg(CONFIG),
                [name if name == 'dry-run' else str(self.root / name)
                 for name in files])
        return status, out.getvalue()


class Portals(PortalsCase):
    def test_vacuous_without_a_library(self):
        self.assertEqual(self.check(config={}), [])

    def test_every_copy_matching_the_library_is_clean(self):
        self.assertEqual(self.check(), [])

    def test_library_edit_flags_every_stale_copy(self):
        self.write('docs/blocks/write-plainly.md',
                   RULE.replace('one sentence', 'one short sentence'))
        findings = self.check()
        self.assertEqual(sorted((finding.tag, finding.path)
                                for finding in findings),
                         [('PORTAL DRIFT', 'AGENTS.md'),
                          ('PORTAL DRIFT', 'wiki/guide.md')])
        message = [finding.message for finding in findings
                   if finding.path == 'wiki/guide.md'][0]
        self.assertIn('fix-portals wiki/guide.md', message)
        self.assertIn('portal line 2 column 67', message)

    def test_fix_rewrites_the_named_files_only(self):
        self.write('docs/blocks/write-plainly.md',
                   RULE.replace('one sentence', 'one short sentence'))
        status, out = self.fix('wiki/guide.md')
        self.assertEqual(status, 0)
        self.assertIn('updated  wiki/guide.md (write-plainly)', out)
        guide = (self.root / 'wiki/guide.md').read_text()
        self.assertIn('one short sentence', guide)
        self.assertIn('Not in the library', guide)
        self.assertEqual([finding.path for finding in self.check()],
                         ['AGENTS.md'])

    def test_dry_run_prints_the_fill_and_writes_nothing(self):
        self.write('docs/blocks/write-plainly.md',
                   RULE.replace('one sentence', 'one short sentence'))
        before = (self.root / 'wiki/guide.md').read_text()
        status, out = self.fix('dry-run', 'wiki/guide.md')
        self.assertEqual(status, 0)
        self.assertIn('would update  wiki/guide.md (write-plainly)', out)
        self.assertIn('one short sentence', out)
        self.assertNotIn('updated  wiki/guide.md', out)
        self.assertEqual((self.root / 'wiki/guide.md').read_text(), before)
        status, out = self.fix('wiki/guide.md')
        self.assertEqual(status, 0)
        self.assertIn('one short sentence',
                      (self.root / 'wiki/guide.md').read_text())

    def test_dry_run_after_a_file_writes_nothing(self):
        self.write('docs/blocks/write-plainly.md',
                   RULE.replace('one sentence', 'one short sentence'))
        before = (self.root / 'wiki/guide.md').read_text()
        status, out = self.fix('wiki/guide.md', 'dry-run')
        self.assertEqual(status, 2)
        self.assertIn('usage:', out)
        self.assertEqual((self.root / 'wiki/guide.md').read_text(), before)

    def test_dry_run_needs_a_file_after_the_word(self):
        status, out = self.fix('dry-run')
        self.assertEqual(status, 2)
        self.assertIn('usage: factcheck fix-portals [dry-run]', out)

    def test_fix_fills_an_empty_portal(self):
        self.write('wiki/guide.md', '# G\n\n<!-- block:write-plainly -->\n'
                   '<!-- /block:write-plainly -->\n')
        status, _ = self.fix('wiki/guide.md')
        self.assertEqual(status, 0)
        self.assertIn('-->\n\n**Write plainly.**',
                      (self.root / 'wiki/guide.md').read_text())
        self.assertEqual(self.check(), [])

    def test_unused_library_file_is_review(self):
        self.write('docs/blocks/orphan.md', 'nobody includes this\n')
        findings = self.check()
        self.assertEqual([(finding.tag, finding.review)
                          for finding in findings],
                         [('UNUSED PORTAL', True)])

    def test_broken_markers_are_a_finding(self):
        self.write('wiki/guide.md', GUIDE.replace(
            '<!-- /block:write-plainly -->\n', ''))
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings],
                         ['BROKEN PORTAL'])
        status, _ = self.fix('wiki/guide.md')
        self.assertEqual(status, 1)

    def test_bad_bindings(self):
        for config in ({'portals': {'dir': 'missing'}},
                       {'portals': {'dir': ''}}):
            with self.subTest(config=config):
                self.assertEqual([finding.tag for finding in
                                  self.check(config)], ['BAD PORTALS'])
        self.write('docs/blocks/write-plainly.txt', RULE)
        self.assertEqual([finding.tag for finding in self.check()],
                         ['BAD PORTALS'])

    def test_scope_reaches_code_comments(self):
        self.write('scripts/tool.sh', '#!/bin/sh\n# block:write-plainly\n'
                   '# stale\n# /block:write-plainly\n')
        config = {'portals': {'dir': 'docs/blocks'},
                  'scopes': {'portals': ['**/*.md', 'scripts/*.sh']}}
        self.assertEqual([(finding.tag, finding.path)
                          for finding in self.check(config)],
                         [('PORTAL DRIFT', 'scripts/tool.sh')])

    def test_library_file_that_is_not_text_is_bad_blocks(self):
        (self.root / 'docs/blocks/diagram.png').write_bytes(
            b'\x89PNG\r\n\x1a\n\xff\xfe')
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings],
                         ['BAD PORTALS'])
        self.assertIn('diagram.png is not UTF-8 text', findings[0].message)
        status, out = self.fix('wiki/guide.md')
        self.assertEqual(status, 2)
        self.assertIn('diagram.png', out)

    def test_document_that_is_not_utf8_is_checked_but_never_rewritten(self):
        stale = AGENTS.replace('one sentence', 'one sentence.')
        raw = stale.encode('utf-8') + b'caf\xe9\n'
        (self.root / 'AGENTS.md').write_bytes(raw)
        self.assertEqual([(finding.tag, finding.path)
                          for finding in self.check()],
                         [('PORTAL DRIFT', 'AGENTS.md')])
        status, out = self.fix('AGENTS.md')
        self.assertEqual(status, 1)
        self.assertIn('AGENTS.md is not UTF-8 text', out)
        self.assertEqual((self.root / 'AGENTS.md').read_bytes(), raw)


class OtherSource(PortalsCase):
    """A marker that names another file than the library's: filled as
    before, and reported as deprecated."""

    def mark(self, note):
        self.write('wiki/guide.md', '<!-- block:write-plainly' + note
                   + ' -->\nold\n<!-- /block:write-plainly -->\n')

    def reported(self):
        return [(finding.tag, finding.review) for finding in self.check()
                if finding.tag == 'PORTAL SOURCE']

    def test_another_file_is_reported_and_still_filled(self):
        for note in (' source="elsewhere/write-plainly.md"',
                     ' -- from .helen/portals/write-plainly.md; edit it there',
                     ' source="docs/blocks/other.md"'):
            with self.subTest(note=note):
                self.mark(note)
                self.assertEqual(self.reported(), [('PORTAL SOURCE', True)])
                status, out = self.fix('wiki/guide.md')
                self.assertEqual(status, 0, out)
                self.assertIn('deprecated', out)
                self.assertIn('Lead with the instruction',
                              (self.root / 'wiki/guide.md').read_text())

    def test_the_library_file_is_not_reported(self):
        for note in ('', ' source="docs/blocks/write-plainly.md"',
                     ' source="./docs/blocks/write-plainly.md"',
                     ' -- from docs/blocks/write-plainly.md'):
            with self.subTest(note=note):
                self.mark(note)
                self.assertEqual(self.reported(), [])
                status, out = self.fix('wiki/guide.md')
                self.assertEqual(status, 0, out)
                self.assertNotIn('deprecated', out)


    def test_a_fill_around_such_a_portal_is_reported(self):
        inner = ('<!-- block:mine source="elsewhere.md" -->\nmine\n'
                 '<!-- /block:mine -->\n')
        for library in (inner.replace('\nmine\n', '\ntheirs\n'), 'new\n'):
            with self.subTest(library=library):
                self.write('docs/blocks/write-plainly.md', library)
                self.write('wiki/guide.md', '<!-- block:write-plainly -->\n'
                           + inner + '<!-- /block:write-plainly -->\n')
                status, out = self.fix('wiki/guide.md')
                self.assertEqual(status, 0, out)
                self.assertIn("portal 'mine' names the source", out)

    def test_a_link_to_the_library_file_is_not_reported(self):
        self.write('shared/write-plainly.md', RULE)
        library = self.root / 'docs/blocks/write-plainly.md'
        library.unlink()
        library.symlink_to(self.root / 'shared/write-plainly.md')
        self.mark(' source="shared/write-plainly.md"')
        self.assertEqual(self.reported(), [])

    def test_a_source_that_cannot_be_looked_at_is_another_file(self):
        self.mark(' source="elsewhere/write-plainly.md"')
        with mock.patch('os.path.samefile', side_effect=PermissionError):
            self.assertEqual(self.reported(), [('PORTAL SOURCE', True)])
            status, out = self.fix('wiki/guide.md')
        self.assertEqual(status, 0, out)
        self.assertIn('deprecated', out)


class NestedPortals(PortalsCase):
    """A portal inside another one. Writing the inner one can change how many
    lines the outer one has, so its range has to be read again."""

    OUTER = ('Before you push:\n<!-- block:run-tests -->\nRun the tests.\n'
             'Read their output.\n<!-- /block:run-tests -->\nThen push.\n')
    PAGE = ('# Guide\n\n<!-- block:before-push -->\nold start\n'
            '<!-- block:run-tests -->\nold step\n<!-- /block:run-tests -->\n'
            'old end\n<!-- /block:before-push -->\n\nafter 1\nafter 2\n')

    def setUp(self):
        super().setUp()
        self.write('docs/blocks/before-push.md', self.OUTER)
        self.write('docs/blocks/run-tests.md',
                   'Run the tests.\nRead their output.\n')
        self.write('nested.md', self.PAGE)

    def test_both_portals_are_written_and_nothing_else_changes(self):
        status, out = self.fix('nested.md')
        self.assertEqual(status, 0, out)
        self.assertEqual(
            (self.root / 'nested.md').read_text(),
            '# Guide\n\n<!-- block:before-push -->\n' + self.OUTER
            + '<!-- /block:before-push -->\n\nafter 1\nafter 2\n')
        self.assertEqual(self.check(), [])

    def test_only_the_inner_portal_is_stale(self):
        self.write('docs/blocks/before-push.md', 'No longer used.\n')
        self.write('nested.md', self.PAGE.replace('before-push', 'own-text'))
        status, out = self.fix('nested.md')
        self.assertEqual((status, out), (0, 'updated  nested.md (run-tests)\n'))
        self.assertEqual(
            (self.root / 'nested.md').read_text(),
            self.PAGE.replace('before-push', 'own-text').replace(
                'old step', 'Run the tests.\nRead their output.'))

    def test_library_files_that_disagree_change_nothing(self):
        self.write('docs/blocks/run-tests.md', 'Run them twice.\n')
        outer_is_current = ('<!-- block:before-push -->\n' + self.OUTER
                            + '<!-- /block:before-push -->\n')
        for page in (self.PAGE, outer_is_current):
            with self.subTest(page=page):
                self.write('nested.md', page)
                status, out = self.fix('nested.md')
                self.assertEqual(status, 1)
                self.assertIn('nested.md', out)
                self.assertIn("'before-push'", out)
                self.assertIn("'run-tests'", out)
                self.assertNotIn('updated', out)
                self.assertEqual((self.root / 'nested.md').read_text(), page)

    def test_a_nested_portal_can_move_to_another_portal(self):
        # Both library files changed: `run-tests` is now inside `after-push`.
        self.write('docs/blocks/before-push.md', 'Push.\n')
        self.write('docs/blocks/after-push.md', self.OUTER)
        for first, second in (('after-push', 'before-push'),
                              ('before-push', 'after-push')):
            with self.subTest(first=first):
                old = {'before-push': self.OUTER, 'after-push': 'Wait.\n'}
                self.write('nested.md', ''.join(
                    f'<!-- block:{name} -->\n{old[name]}<!-- /block:{name} -->\n'
                    for name in (first, second)))
                status, out = self.fix('nested.md')
                self.assertEqual(status, 0, out)
                self.assertEqual(self.check(), [])

    def test_a_library_file_with_a_name_that_the_page_has_already(self):
        page = (self.PAGE.replace('run-tests', 'own-text')
                + '<!-- block:run-tests -->\nx\n<!-- /block:run-tests -->\n')
        self.write('nested.md', page)
        status, out = self.fix('nested.md')
        self.assertEqual(status, 1)
        self.assertIn("'run-tests' starts a second time", out)
        self.assertEqual((self.root / 'nested.md').read_text(), page)

    def test_overlapping_portals_change_nothing(self):
        page = ('<!-- block:before-push -->\na\n<!-- block:run-tests -->\nb\n'
                '<!-- /block:before-push -->\nc\n<!-- /block:run-tests -->\n')
        self.write('nested.md', page)
        status, out = self.fix('nested.md')
        self.assertEqual(status, 1)
        self.assertNotIn('updated', out)
        self.assertEqual((self.root / 'nested.md').read_text(), page)

    def test_portals_side_by_side_that_change_length(self):
        self.write('docs/blocks/before-push.md', 'one\ntwo\nthree\n')
        self.write('nested.md', '<!-- block:run-tests -->\nx\n'
                   '<!-- /block:run-tests -->\nbetween\n'
                   '<!-- block:before-push -->\n<!-- /block:before-push -->\n'
                   'after\n')
        status, out = self.fix('nested.md')
        self.assertEqual(
            (status, out), (0, 'updated  nested.md (run-tests, before-push)\n'))
        self.assertEqual(
            (self.root / 'nested.md').read_text(),
            '<!-- block:run-tests -->\nRun the tests.\nRead their output.\n'
            '<!-- /block:run-tests -->\nbetween\n<!-- block:before-push -->\n'
            '\none\ntwo\nthree\n\n<!-- /block:before-push -->\nafter\n')

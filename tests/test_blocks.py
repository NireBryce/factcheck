"""blocks: a document's copy of a library block that differs from the
library file is a hard finding, `fix-blocks` rewrites it, an unused
library block is a REVIEW, and broken markers and bad bindings are
findings of their own. The fixtures use the consumer case the check was
written for: one rule passage shared by AGENTS.md and a wiki page."""
import contextlib
import io

from .helpers import Tree

from factcheck.checks import blocks as blocks_check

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
Not a library block, so not this check's.
<!-- /block:local-only -->
"""

CONFIG = {'blocks': {'dir': 'docs/blocks'}}


class Blocks(Tree):
    def setUp(self):
        super().setUp()
        self.write('docs/blocks/write-plainly.md', RULE)
        self.write('AGENTS.md', AGENTS)
        self.write('wiki/guide.md', GUIDE)

    def check(self, config=CONFIG):
        return blocks_check.check_blocks(self.root, self.cfg(config))

    def fix(self, *files):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = blocks_check.fix_blocks(
                self.root, self.cfg(CONFIG),
                [str(self.root / name) for name in files])
        return status, out.getvalue()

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
                         [('BLOCK DRIFT', 'AGENTS.md'),
                          ('BLOCK DRIFT', 'wiki/guide.md')])
        message = [finding.message for finding in findings
                   if finding.path == 'wiki/guide.md'][0]
        self.assertIn('fix-blocks wiki/guide.md', message)
        self.assertIn('block line 2 column 67', message)

    def test_fix_rewrites_the_named_files_only(self):
        self.write('docs/blocks/write-plainly.md',
                   RULE.replace('one sentence', 'one short sentence'))
        status, out = self.fix('wiki/guide.md')
        self.assertEqual(status, 0)
        self.assertIn('updated  wiki/guide.md (write-plainly)', out)
        guide = (self.root / 'wiki/guide.md').read_text()
        self.assertIn('one short sentence', guide)
        self.assertIn('Not a library block', guide)
        self.assertEqual([finding.path for finding in self.check()],
                         ['AGENTS.md'])

    def test_fix_fills_an_empty_block(self):
        self.write('wiki/guide.md', '# G\n\n<!-- block:write-plainly -->\n'
                   '<!-- /block:write-plainly -->\n')
        status, _ = self.fix('wiki/guide.md')
        self.assertEqual(status, 0)
        self.assertIn('-->\n\n**Write plainly.**',
                      (self.root / 'wiki/guide.md').read_text())
        self.assertEqual(self.check(), [])

    def test_unused_library_block_is_review(self):
        self.write('docs/blocks/orphan.md', 'nobody includes this\n')
        findings = self.check()
        self.assertEqual([(finding.tag, finding.review)
                          for finding in findings],
                         [('UNUSED BLOCK', True)])

    def test_broken_markers_are_a_finding(self):
        self.write('wiki/guide.md', GUIDE.replace(
            '<!-- /block:write-plainly -->\n', ''))
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings],
                         ['BROKEN BLOCK'])
        status, _ = self.fix('wiki/guide.md')
        self.assertEqual(status, 1)

    def test_bad_bindings(self):
        for config in ({'blocks': {'dir': 'missing'}},
                       {'blocks': {'dir': ''}}):
            with self.subTest(config=config):
                self.assertEqual([finding.tag for finding in
                                  self.check(config)], ['BAD BLOCKS'])
        self.write('docs/blocks/write-plainly.txt', RULE)
        self.assertEqual([finding.tag for finding in self.check()],
                         ['BAD BLOCKS'])

    def test_scope_reaches_code_comments(self):
        self.write('scripts/tool.sh', '#!/bin/sh\n# block:write-plainly\n'
                   '# stale\n# /block:write-plainly\n')
        config = {'blocks': {'dir': 'docs/blocks'},
                  'scopes': {'blocks': ['**/*.md', 'scripts/*.sh']}}
        self.assertEqual([(finding.tag, finding.path)
                          for finding in self.check(config)],
                         [('BLOCK DRIFT', 'scripts/tool.sh')])

    def test_library_file_that_is_not_text_is_bad_blocks(self):
        (self.root / 'docs/blocks/diagram.png').write_bytes(
            b'\x89PNG\r\n\x1a\n\xff\xfe')
        findings = self.check()
        self.assertEqual([finding.tag for finding in findings],
                         ['BAD BLOCKS'])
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
                         [('BLOCK DRIFT', 'AGENTS.md')])
        status, out = self.fix('AGENTS.md')
        self.assertEqual(status, 1)
        self.assertIn('AGENTS.md is not UTF-8 text', out)
        self.assertEqual((self.root / 'AGENTS.md').read_bytes(), raw)

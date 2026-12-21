"""Fixture tests for plugins/book_summary.py, the `book-summary` check:
a chapter SUMMARY.md does not link, and a date in chapter prose."""
import pathlib

from factcheck.testing import Tree, run_check

PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins' / 'book_summary.py'
CONFIG = {'plugins': {'load': [str(PLUGIN)]}, 'book-summary': {'src': 'book/src'}}
SUMMARY = '# Summary\n\n[Intro](intro.md)\n\n- [Walk](part/walk.md#start)\n'


class BookSummary(Tree):
    def findings(self, config=CONFIG):
        return run_check('book-summary', self.root, config)

    def write_book(self):
        self.write('book/src/SUMMARY.md', SUMMARY)
        self.write('book/src/intro.md', '# Intro\n\nText.\n')
        self.write('book/src/part/walk.md', '# Walk\n\n## Start\n')

    def test_listed_chapters_pass(self):
        self.write_book()
        self.assertEqual(self.findings(), [])

    def test_unlisted_chapter_is_found(self):
        self.write_book()
        self.write('book/src/extra.md', '# Extra\n')
        found = self.findings()
        self.assertEqual([item.tag for item in found], ['BOOK UNLISTED'])
        self.assertIn('extra.md', found[0].path)

    def test_missing_summary_is_found(self):
        self.write('book/src/intro.md', '# Intro\n')
        self.assertEqual([item.tag for item in self.findings()], ['BOOK SUMMARY'])

    def test_date_in_prose_is_found(self):
        self.write_book()
        self.write('book/src/intro.md', '# Intro\n\nAs of 2026-12-21 it works.\n')
        found = self.findings()
        self.assertEqual([item.tag for item in found], ['BOOK DATE'])
        self.assertTrue(found[0].path.endswith('intro.md:3'))

    def test_date_in_code_or_marked_line_passes(self):
        self.write_book()
        self.write('book/src/intro.md',
                   '# Intro\n\n`_Last modified: 2026-01-15_`\n\n'
                   '```md\n_Last modified: 2026-01-15_\n```\n\n'
                   'Released 2026-01-15. <!-- date-ok: a release date -->\n')
        self.assertEqual(self.findings(), [])

    def test_unconfigured_check_reports_nothing(self):
        self.write('book/src/extra.md', '# Extra\n')
        self.assertEqual(self.findings({'plugins': {'load': [str(PLUGIN)]}}), [])

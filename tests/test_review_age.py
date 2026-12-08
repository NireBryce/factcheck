"""review-age: due entries as REVIEW named by heading or line, the age
threshold, files narrowing, several watches, fenced code skipped, and the
hard findings for a bad date or a bad config."""
import datetime
from unittest import mock

from .helpers import Tree

from factcheck.checks import review_age

PATTERN = r'^_Checked: (?P<date>\d{4}-\d{2}-\d{2})_$'
TODAY = datetime.date(2026, 12, 5)
PAGE = ('# Concepts\n\n'
        '## Alpha\n_Checked: 2026-12-01_\n\n'
        '## Beta\n_Checked: 2026-10-01_\n\n'
        '```\n_Checked: 2020-01-01_\n```\n')


class ReviewAge(Tree):
    def findings(self, data):
        with mock.patch.object(review_age, 'today', return_value=TODAY):
            return review_age.check_review_age(self.root, self.cfg(data))

    def watch(self, **extra):
        return {'review-age': {'pattern': PATTERN, **extra}}

    def test_off_without_a_pattern(self):
        self.write('docs/c.md', PAGE)
        self.assertEqual(self.findings({}), [])

    def test_old_entry_is_review_named_by_heading(self):
        self.write('docs/c.md', PAGE)
        found = self.findings(self.watch(days=30, action='run the pass'))
        self.assertEqual([(item.tag, item.path, item.review)
                          for item in found],
                         [('REVIEW-AGE', 'docs/c.md', True)])
        self.assertIn('1 reviewed 30+ days ago: Beta (2026-10-01)',
                      found[0].message)
        self.assertIn('-- run the pass', found[0].message)

    def test_fenced_lines_are_skipped(self):
        self.write('docs/c.md', PAGE)
        found = self.findings(self.watch(days=30))
        self.assertNotIn('2020-01-01', found[0].message)

    def test_threshold_is_inclusive(self):
        self.write('docs/c.md', '# T\n\n## Edge\n_Checked: 2026-11-05_\n')
        self.assertEqual(len(self.findings(self.watch(days=30))), 1)
        self.assertEqual(self.findings(self.watch(days=31)), [])

    def test_label_line(self):
        self.write('docs/c.md', PAGE)
        found = self.findings(self.watch(label='line'))
        self.assertIn('line 7 (2026-10-01)', found[0].message)

    def test_files_narrow_the_pages(self):
        self.write('docs/c.md', PAGE)
        self.write('other/c.md', PAGE)
        found = self.findings(self.watch(files=['docs/*.md']))
        self.assertEqual([item.path for item in found], ['docs/c.md'])

    def test_several_watches(self):
        self.write('docs/c.md', PAGE + '_Swept: 2026-01-01_\n')
        data = {'review-age': [
            {'pattern': PATTERN},
            {'pattern': r'^_Swept: (?P<date>[\d-]+)_$', 'label': 'line'}]}
        self.assertEqual(len(self.findings(data)), 2)

    def test_future_and_unreal_dates_are_hard(self):
        self.write('docs/c.md', '# T\n\n## A\n_Checked: 2027-01-01_\n\n'
                                '## B\n_Checked: 2026-02-30_\n')
        found = self.findings(self.watch())
        self.assertEqual([(item.tag, item.review) for item in found],
                         [('BAD REVIEW DATE', False)] * 2)

    def test_bad_config_is_hard(self):
        self.write('docs/c.md', PAGE)
        for data in ({'review-age': {'pattern': r'^_Checked: (\S+)_$'}},
                     {'review-age': {'pattern': '('}},
                     self.watch(label='title')):
            found = self.findings(data)
            self.assertEqual([item.tag for item in found],
                             ['REVIEW-AGE CONFIG'], data)

    def test_malformed_values_are_config_findings_not_crashes(self):
        self.write('docs/c.md', PAGE)
        for data in (self.watch(days='x'), self.watch(days=-1),
                     self.watch(days=True), self.watch(files='docs/*.md'),
                     self.watch(files=[1]), {'review-age': {'pattern': 5}},
                     {'review-age': {'days': 30}},
                     {'review-age': [1, {'pattern': PATTERN, 'days': 400}]}):
            found = self.findings(data)
            self.assertEqual([item.tag for item in found],
                             ['REVIEW-AGE CONFIG'], data)

    def test_days_zero_makes_every_entry_due(self):
        self.write('docs/c.md', PAGE)
        found = self.findings(self.watch(days=0))
        self.assertIn('2 reviewed 0+ days ago', found[0].message)

    def test_optional_date_group_that_took_no_part_is_skipped(self):
        self.write('docs/c.md', '# T\n\n_x_\n')
        found = self.findings({'review-age': {
            'pattern': r'^(?P<date>\d{4}-\d{2}-\d{2})?_x_$'}})
        self.assertEqual(found, [])

    def test_date_not_in_yyyy_mm_dd_form_is_bad(self):
        self.write('docs/c.md', '# T\n\n_Checked: 20200101_\n')
        found = self.findings({'review-age': {
            'pattern': r'^_Checked: (?P<date>\S+)_$'}})
        self.assertEqual([item.tag for item in found], ['BAD REVIEW DATE'])

    def test_heading_label_falls_back_to_line_without_a_heading(self):
        self.write('docs/c.md', 'intro\n_Checked: 2020-01-01_\n')
        found = self.findings(self.watch())
        self.assertIn('line 2 (2020-01-01)', found[0].message)

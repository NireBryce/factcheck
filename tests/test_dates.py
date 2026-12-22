"""dates: line shape and position, and the future-date guard."""
import datetime
import pathlib
import unittest

from .helpers import Tree

from factcheck.bundled import dates


class Dates(Tree):
    def findings(self, data=None):
        return dates.check_dates(self.root, self.cfg(data))

    def test_clean(self):
        self.write('wiki/p.md', '# P\n\n_Last modified: 2026-10-01_\n\n## A\n')
        self.assertEqual(self.findings(), [])

    def test_missing_line(self):
        self.write('wiki/p.md', '# P\n\n## A\n')
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].tag, 'MISSING LAST-MODIFIED')

    def test_wrong_shape_is_missing(self):
        # A trailing word or a missing underscore is a finding.
        for line in ('_Last modified: 2026-10-01_ today\n',
                     'Last modified: 2026-10-01\n'):
            self.write('wiki/p.md', f'# P\n\n{line}\n## A\n')
            findings = self.findings()
            self.assertEqual(len(findings), 1, line)
            self.assertEqual(findings[0].tag, 'MISSING LAST-MODIFIED', line)

    def test_future_date(self):
        future = datetime.date.today() + datetime.timedelta(days=2)
        self.write('wiki/p.md',
                   f'# P\n\n_Last modified: {future}_\n\n## A\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['FUTURE DATE'])

    def test_impossible_date_is_a_finding_not_a_crash(self):
        # The line regex matches this date, but February has no 30th.
        self.write('wiki/p.md', '# P\n\n_Last modified: 2026-02-30_\n\n## A\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['INVALID DATE'])
        self.assertIn('2026-02-30', findings[0].message)

    def test_last_modified_is_none_for_an_impossible_date(self):
        rx = dates.line_regex(self.cfg())
        self.assertIsNone(dates.last_modified(
            '# P\n\n_Last modified: 2026-13-01_\n', rx))
        self.assertEqual(dates.last_modified(
            '# P\n\n_Last modified: 2026-02-28_\n', rx),
            datetime.date(2026, 2, 28))

    def test_no_title_line_is_skipped(self):
        self.write('notes.md', 'plain text, no markdown title\n')
        self.assertEqual(self.findings(), [])

    def test_exempt_pages_are_skipped(self):
        cfg = {'dates': {'exempt': ['^README\\.md$']}}
        self.write('README.md', '# Readme\n\nNo date line here.\n')
        self.write('wiki/p.md', '# P\n\n## A\n')
        found = dates.check_dates(self.root, self.cfg(cfg))
        self.assertEqual([(finding.tag, pathlib.Path(finding.path).name)
                          for finding in found],
                         [('MISSING LAST-MODIFIED', 'p.md')])

    def test_line_format_is_configurable(self):
        cfg = {'dates': {'line': 'Modified: {date}'}}
        self.write('wiki/p.md', '# P\n\nModified: 2026-10-01\n\n## A\n')
        self.assertEqual(self.findings(cfg), [])
        self.write('wiki/p.md', '# P\n\n## A\n')
        found = self.findings(cfg)
        self.assertEqual([finding.tag for finding in found],
                         ['MISSING LAST-MODIFIED'])
        # The message quotes the configured line, the one to add.
        self.assertIn('`Modified: YYYY-MM-DD`', found[0].message)


SKILL = ('---\nname: s\ndescription: Does a thing.\n---\n\n# S\n\n'
         '## Applies to\n\nBody.\n')
BOTTOM_CFG = {'scopes': {'pages': ['wiki/**/*.md'],
                         'skills': ['.agents/skills/**/SKILL.md']},
              'dates': {'scopes': {'skills': 'bottom'}}}


class DatesBottom(Tree):
    def findings(self, data=BOTTOM_CFG):
        return [(finding.tag, pathlib.Path(finding.path).name)
                for finding in dates.check_dates(self.root, self.cfg(data))]

    def test_bottom_line_well_formed(self):
        self.write('.agents/skills/s/SKILL.md',
                   SKILL + '\n_Last modified: 2026-12-14_\n\n')
        self.write('wiki/p.md', '# P\n\n_Last modified: 2026-10-01_\n')
        self.assertEqual(self.findings(), [])

    def test_bottom_line_missing(self):
        self.write('.agents/skills/s/SKILL.md', SKILL)
        self.assertEqual(self.findings(),
                         [('MISSING LAST-MODIFIED', 'SKILL.md')])

    def test_bottom_line_not_at_bottom(self):
        self.write('.agents/skills/s/SKILL.md',
                   SKILL.replace('Body.', '_Last modified: 2026-12-14_\n\nBody.'))
        self.assertEqual(self.findings(),
                         [('MISPLACED LAST-MODIFIED', 'SKILL.md')])

    def test_bottom_line_future_date(self):
        future = datetime.date.today() + datetime.timedelta(days=2)
        self.write('.agents/skills/s/SKILL.md',
                   SKILL + f'\n_Last modified: {future}_\n')
        self.assertEqual(self.findings(), [('FUTURE DATE', 'SKILL.md')])

    def test_pages_still_top_when_another_scope_is_listed(self):
        self.write('wiki/p.md', '# P\n\n## A\n\n_Last modified: 2026-10-01_\n')
        self.assertEqual(self.findings(), [('MISSING LAST-MODIFIED', 'p.md')])

    def test_unlisted_scope_is_not_checked(self):
        self.write('.agents/skills/s/SKILL.md', SKILL)
        cfg = {'scopes': BOTTOM_CFG['scopes']}
        self.assertEqual(self.findings(cfg), [])

    def test_bad_position_and_undefined_scope_are_config_findings(self):
        cfg = {'scopes': {'pages': ['wiki/**/*.md']},
               'dates': {'scopes': {'pages': 'middle', 'skills': 'bottom'}}}
        found = dates.check_dates(self.root, self.cfg(cfg))
        self.assertEqual([(finding.tag, finding.path) for finding in found],
                         [('DATES CONFIG', '[dates.scopes] pages'),
                          ('DATES CONFIG', '[dates.scopes] skills')])


if __name__ == '__main__':
    unittest.main()

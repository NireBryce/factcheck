"""paths: backticked filenames that name no tracked file, as REVIEW
findings; suffix matching, ./ and ../ normalisation, opt-outs, opt-in."""
import subprocess

from .helpers import Tree

from factcheck.checks import paths

ON = {'paths': {'enable': True}}


class Paths(Tree):
    def setUp(self):
        super().setUp()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.write('factcheck/checks/links.py', 'x\n')
        self.write('docs/guide.md', 'x\n')
        self.write('untracked.py', 'x\n')

    def findings(self, doc, data=ON):
        self.write('README.md', doc)
        subprocess.run(['git', '-C', str(self.root), 'add',
                        'factcheck', 'docs', 'README.md'], check=True)
        return paths.check_paths(self.root, self.cfg(data))

    def test_full_short_and_relative_mentions_resolve(self):
        self.assertEqual(self.findings(
            '`factcheck/checks/links.py`, `checks/links.py`, `links.py`, '
            '`../docs/guide.md`, `./docs/guide.md`\n'), [])

    def test_missing_and_untracked_are_review_findings(self):
        findings = self.findings('see `checks/gone.py`\nand `untracked.py`\n')
        self.assertEqual([(finding.path, finding.review)
                          for finding in findings],
                         [('README.md:1', True), ('README.md:2', True)])
        self.assertIn('`checks/gone.py`', findings[0].message)

    def test_partial_segment_does_not_match(self):
        # `inks.py` is a suffix of the string but not of a path segment.
        self.assertEqual(len(self.findings('`inks.py`\n')), 1)

    def test_opt_outs(self):
        doc = ('`old.py` was renamed <!-- path-ok: history -->\n'
               '`nixpkgs/modules/x.nix`\n')
        data = {'paths': {'enable': True, 'ignore': ['^nixpkgs/']}}
        self.assertEqual(self.findings(doc, data), [])

    def test_exts_bind_what_counts_as_a_file(self):
        data = {'paths': {'enable': True, 'exts': ['.rs']}}
        self.assertEqual(len(self.findings('`gone.py` `gone.rs`\n', data)), 1)

    def test_a_line_number_after_the_name_is_dropped(self):
        self.assertEqual(self.findings(
            '`checks/links.py:12` and `checks/links.py:3-9`\n'), [])
        findings = self.findings('`checks/gone.py:12`\n')
        self.assertEqual(len(findings), 1)
        self.assertIn('`checks/gone.py`', findings[0].message)

    def test_fenced_code_is_skipped(self):
        self.assertEqual(self.findings('```\n`gone.py`\n```\n'), [])
        self.assertEqual(len(self.findings('```\n```\n`gone.py`\n')), 1)

    def test_only_leading_dot_segments_are_dropped(self):
        # Dropping the middle `..` would turn this into the tracked
        # `factcheck/checks/links.py`.
        self.assertEqual(len(self.findings(
            '`factcheck/../checks/links.py`\n')), 1)
        self.assertEqual(self.findings('`/factcheck/checks/links.py`\n'), [])

    def test_off_unless_enabled(self):
        self.assertEqual(self.findings('`gone.py`\n', {}), [])


class NotARepo(Tree):
    def test_reports_once_instead_of_crashing(self):
        self.write('README.md', '`gone.py`\n')
        findings = paths.check_paths(self.root, self.cfg(ON))
        self.assertEqual([(finding.tag, finding.review)
                          for finding in findings],
                         [('PATHS NEEDS GIT', True)])

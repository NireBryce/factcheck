"""The layouts of a run's findings: one line per finding, grouped by file
for a person at a terminal, and one JSON object per finding. Also which
layout a run picks, and the line numbers the checks give."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from factcheck import cli, report
from factcheck.findings import Finding, at_line

SEE = 'fix the link or restore the target'
LINK = Finding('BROKEN LINK', 'README.md:12', '(a.md) is gone', see=SEE)
ANCHOR = Finding('BROKEN ANCHOR', 'README.md:3', '(b.md#x) is gone', see=SEE)
OTHER = Finding('BROKEN LINK', 'docs/use.md:5', '(c.md) is gone', see=SEE)
SOFT = Finding('STALE PATH', 'docs/use.md:9', '`d.py` is gone', review=True,
               see='mark it')


class Terminal(io.StringIO):
    def isatty(self):
        return True


def grouped(*findings, width=80, color=False):
    return '\n'.join(report.grouped(findings, width, color))


class Grouped(unittest.TestCase):
    def test_findings_are_grouped_by_file_and_sorted_by_line(self):
        self.assertEqual(grouped(LINK, OTHER, ANCHOR), '''\
README.md
  line  3  BROKEN ANCHOR  (b.md#x) is gone
  line 12  BROKEN LINK    (a.md) is gone

docs/use.md
  line 5  BROKEN LINK  (c.md) is gone

How to fix
  BROKEN LINK, BROKEN ANCHOR: fix the link or restore the target

Failed: 3 findings in 2 files''')

    def test_a_review_finding_shows_its_own_tag(self):
        out = grouped(SOFT)
        self.assertIn('  line 9  REVIEW STALE PATH  `d.py` is gone', out)
        self.assertIn('  STALE PATH: mark it', out)
        self.assertTrue(out.endswith('Passed: 1 finding to review in 1 file'))

    def test_a_run_that_did_not_finish_has_not_passed(self):
        out = report.grouped([SOFT], 80, False, finished=False)
        self.assertEqual(out[-1], '1 finding to review in 1 file')

    def test_a_tag_that_is_the_word_review_is_not_doubled(self):
        out = grouped(Finding('REVIEW', 'a.md', 'too long', review=True))
        self.assertIn('  REVIEW  too long', out)

    def test_review_findings_are_counted_separately(self):
        self.assertTrue(grouped(LINK, SOFT).endswith(
            'Failed: 1 finding in 1 file, and 1 more to review'))

    def test_a_finding_without_a_line_comes_first_and_stays_aligned(self):
        whole = Finding('NO NAME', 'README.md', 'has no name')
        self.assertIn('           NO NAME      has no name\n'
                      '  line 12  BROKEN LINK  (a.md) is gone',
                      grouped(LINK, whole))

    def test_a_path_object_is_grouped_with_the_same_file(self):
        # A plugin may give a pathlib.Path; the `lines` layout prints it.
        out = grouped(Finding('ONE', Path('docs/use.md'), 'first'), OTHER)
        self.assertEqual(out.count('docs/use.md'), 1)
        self.assertIn('Failed: 2 findings in 1 file', out)

    def test_a_finding_without_a_tag_prints(self):
        soft = Finding(None, 'a.md:1', 'soft', review=True, see='look')
        hard = Finding(None, 'a.md:2', 'hard')
        out = grouped(soft, hard)
        self.assertIn('  line 1  REVIEW  soft', out)
        self.assertIn('  line 2  None    hard', out)
        self.assertEqual(report.lines([soft])[0], 'REVIEW   a.md:1: soft')

    def test_a_line_range_is_kept(self):
        self.assertIn('  lines 4-6  TAG  message',
                      grouped(Finding('TAG', 'a.md:4-6', 'message')))

    def test_long_messages_wrap_to_the_width(self):
        long = Finding('TAG', 'a.md:1', 'word ' * 40)
        lines = grouped(long, width=60).splitlines()
        self.assertTrue(all(len(line) <= 60 for line in lines), lines)
        self.assertTrue(lines[2].startswith(' ' * len('  line 1  TAG  ')))

    def test_wrapping_does_not_break_a_path(self):
        path = 'docs/' + 'long-name/' * 9 + 'page.md'
        self.assertIn(path, grouped(Finding('TAG', 'a.md:1', f'x {path} y'),
                                    width=60))

    def test_a_long_tag_puts_the_message_on_its_own_line(self):
        finding = Finding('A VERY LONG TAG FOR A FINDING', 'a.md:1', 'word ' * 9)
        lines = grouped(finding, width=60).splitlines()
        self.assertEqual(lines[1], '  line 1  A VERY LONG TAG FOR A FINDING')
        self.assertTrue(lines[2].startswith('      word'))

    def test_color_separates_hard_from_review(self):
        out = grouped(LINK, SOFT, color=True)
        self.assertIn(f'{report.RED}BROKEN LINK{report.RESET}', out)
        self.assertIn(f'{report.YELLOW}REVIEW STALE PATH{report.RESET}', out)
        self.assertNotIn('\x1b', grouped(LINK, SOFT))


class Json(unittest.TestCase):
    def test_one_object_per_finding(self):
        line, = report.json_lines([LINK])
        self.assertEqual(json.loads(line),
                         {'tag': 'BROKEN LINK', 'path': 'README.md:12',
                          'message': '(a.md) is gone', 'review': False,
                          'see': SEE})

    def test_a_finding_without_advice_has_no_see_key(self):
        line, = report.json_lines([Finding('TAG', 'a.md', 'message')])
        self.assertNotIn('see', json.loads(line))

    def test_a_path_object_is_a_string_and_a_missing_tag_is_null(self):
        line, = report.json_lines([Finding(None, Path('a.md'), 'message',
                                           review=True)])
        entry = json.loads(line)
        self.assertEqual(entry['path'], 'a.md')
        self.assertIsNone(entry['tag'])
        self.assertTrue(entry['review'])


    def test_a_tag_and_advice_that_are_not_text_print_as_text(self):
        # A plugin may use its own types, such as an enum, for either.
        finding = Finding(Path('TAG'), 'a.md', 'message', see=Path('b.md'))
        entry = json.loads(report.json_lines([finding])[0])
        self.assertEqual((entry['tag'], entry['see']), ('TAG', 'b.md'))


class AtLine(unittest.TestCase):
    def test_counts_newlines_before_the_offset(self):
        text = 'one\ntwo\nthree\n'
        self.assertEqual(at_line('a.md', text, 0), 'a.md:1')
        self.assertEqual(at_line('a.md', text, text.index('three')), 'a.md:3')


class Runs(unittest.TestCase):
    """A run of the command line on a small repository."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / 'page.md').write_text(
            '# Page\n\n```\n[x](skip.md)\n```\n\n'
            'See [a](gone.md),\n[b](#nowhere) and\n`just nope`, '
            'skill `nope`.\nIn all five hosts.\n')
        (self.root / 'justfile').write_text('ok:\n\ttrue\n')
        (self.root / '.agents').mkdir()
        (self.root / '.agents/factcheck').write_text(
            '[counts]\nclasses = []\n[counts.counters]\ntotal = 3\n'
            '[paths]\nenable = true\n')

    def run_cli(self, *argv, out=None, **env):
        out = out or io.StringIO()
        clean = {name: value for name, value in os.environ.items()
                 if name not in ('NO_COLOR', 'TERM')}
        with mock.patch.dict(os.environ, {**clean, 'TERM': 'xterm', **env},
                             clear=True):
            code = cli.main(['--root', str(self.root), *argv], out=out)
        return code, out.getvalue()

    def test_checks_give_the_line_they_found(self):
        for name, line in (('links', 7), ('anchors', 8), ('recipes', 9),
                           ('skills', 9), ('counts', 10)):
            with self.subTest(check=name):
                code, out = self.run_cli(name)
                self.assertEqual(code, 1, out)
                self.assertIn(f'  page.md:{line}: ', out)

    def test_a_pipe_gets_one_line_per_finding(self):
        _, out = self.run_cli('links')
        self.assertTrue(out.startswith('BROKEN LINK  page.md:7: '), out)

    def test_a_terminal_gets_the_grouped_layout_with_color(self):
        code, out = self.run_cli('links', out=Terminal())
        self.assertEqual(code, 1)
        self.assertIn('page.md', out.splitlines()[0])
        self.assertIn(report.RED, out)
        self.assertIn('Failed: 1 finding in 1 file', out)

    def test_no_color_and_a_dumb_terminal_turn_color_off(self):
        for env in ({'NO_COLOR': '1'}, {'TERM': 'dumb'}):
            with self.subTest(env=env):
                _, out = self.run_cli('links', out=Terminal(), **env)
                self.assertNotIn('\x1b', out)
                self.assertTrue(out.startswith('page.md\n'), out)

    def test_an_empty_no_color_leaves_color_on(self):
        _, out = self.run_cli('links', out=Terminal(), NO_COLOR='')
        self.assertIn('\x1b', out)

    def test_format_selects_the_layout(self):
        _, out = self.run_cli('links', '--format', 'grouped')
        self.assertTrue(out.startswith('page.md\n'), out)
        self.assertNotIn('\x1b', out)
        _, out = self.run_cli('links', '--format=lines', out=Terminal())
        self.assertTrue(out.startswith('BROKEN LINK  page.md:7: '), out)

    def test_an_unknown_format_is_a_usage_error(self):
        code, out = self.run_cli('links', '--format=yaml')
        self.assertEqual(code, 2)
        self.assertIn('auto, lines, grouped or json', out)

    def test_json_format_prints_one_object_per_finding(self):
        code, out = self.run_cli('links', '--format=json')
        self.assertEqual(code, 1, out)
        entry, = (json.loads(line) for line in out.splitlines())
        self.assertEqual(entry['tag'], 'BROKEN LINK')
        self.assertEqual(entry['path'], 'page.md:7')
        self.assertFalse(entry['review'])

    def test_json_format_keeps_early_errors_off_stdout(self):
        for argv in (('--format=json', 'check', '--bogus'),
                     ('--format', 'json', '--config', 'missing.toml')):
            with self.subTest(argv=argv):
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    code, out = self.run_cli(*argv)
                self.assertEqual(code, 2)
                self.assertEqual(out, '')
                self.assertTrue(err.getvalue())

    def test_json_format_puts_the_status_lines_on_stderr(self):
        # A run whose findings are REVIEW only says so on stderr (issue
        # 217), while stdout holds nothing but the JSON objects.
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code, out = self.run_cli('paths', '--format=json')
        self.assertEqual(code, 0)
        entry, = (json.loads(line) for line in out.splitlines())
        self.assertTrue(entry['review'])
        self.assertIn('not failing on those alone', err.getvalue())
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code, out = self.run_cli('paths', '--format=json',
                                     '--fail-on-review')
        self.assertEqual(code, 1)
        self.assertIn('REVIEW findings fail this run', err.getvalue())

    def test_fail_on_review_fails_a_run_that_has_only_review_findings(self):
        # Outside git, `paths` reports a REVIEW finding (issue 219), which
        # on its own never fails a run.
        code, out = self.run_cli('paths')
        self.assertEqual(code, 0, out)
        self.assertIn('not failing on those alone', out)
        for layout in ('lines', 'grouped'):
            with self.subTest(layout=layout):
                code, out = self.run_cli('paths', '--fail-on-review',
                                         '--format=' + layout)
                self.assertEqual(code, 1, out)
                self.assertIn('REVIEW findings fail this run '
                              '(--fail-on-review)', out)
                self.assertNotIn('Passed:', out)
                if layout == 'grouped':
                    self.assertIn('Failed: 1 finding to review in 1 file',
                                  out)

    def test_fail_on_review_leaves_other_runs_alone(self):
        code, out = self.run_cli('checks', '--fail-on-review')
        self.assertEqual(code, 0, out)
        self.assertNotIn('REVIEW findings fail this run', out)
        code, out = self.run_cli('links', '--fail-on-review')
        self.assertEqual(code, 1, out)
        self.assertNotIn('REVIEW findings fail this run', out)

    def test_both_layouts_exit_the_same(self):
        for name in ('links', 'siblings', 'rules', 'paths'):
            with self.subTest(check=name):
                self.assertEqual(
                    self.run_cli(name, '--format=lines')[0],
                    self.run_cli(name, '--format=grouped')[0])
                self.assertEqual(
                    self.run_cli(name, '--format=lines')[0],
                    self.run_cli(name, '--format=json')[0])


if __name__ == '__main__':
    unittest.main()

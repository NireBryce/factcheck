"""A line ends at a newline and nowhere else, so a line number in a finding is
the one an editor shows, and a fixer keeps every other character. `str.
splitlines` also splits at a form feed, U+2028 and others."""
import unittest

from .helpers import Tree

from factcheck import markers, pins
from factcheck.bundled import lessons
from factcheck.checks import skillfiles
from factcheck.findings import at_line
from factcheck.mdcore import fences
from factcheck.textfile import split_lines

ODD = 'one\ftwo\u2028three\x0bfour\x85five'


class SplitLines(unittest.TestCase):
    def test_only_a_newline_ends_a_line(self):
        self.assertEqual(split_lines(f'{ODD}\nnext\n'), [ODD, 'next'])

    def test_the_last_newline_does_not_start_a_line(self):
        for text, lines in (('', []), ('\n', ['']), ('a', ['a']),
                            ('a\n\n', ['a', ''])):
            with self.subTest(text=text):
                self.assertEqual(split_lines(text), lines)
                self.assertEqual(text.splitlines(), lines)

    def test_a_carriage_return_before_the_newline_is_dropped(self):
        self.assertEqual(split_lines('a\r\nb\r\n'), ['a', 'b'])

    def test_keepends_gives_back_the_text(self):
        for text in (f'{ODD}\r\nb\n\nc', '', '\n'):
            self.assertEqual(''.join(split_lines(text, keepends=True)), text)

    def test_at_line_agrees(self):
        text = f'{ODD}\n\n{ODD} x\n'
        self.assertEqual(at_line('a', text, text.index('x')), 'a:3')
        self.assertIn('x', split_lines(text)[2])


class FindingLines(Tree):
    """Each file has the odd characters on line 3 and the problem on a line
    after them, found here by searching for a word that is on it."""

    def check_lines(self, findings, text, word):
        line = 1 + next(number for number, line
                        in enumerate(text.split('\n')) if word in line)
        self.assertTrue(findings)
        for finding in findings:
            self.assertTrue(finding.path.endswith(f':{line}'),
                            (finding.path, line))

    def test_lessons_index(self):
        text = f'# L\n\n{ODD}\n\n- **§1** bad\n'
        self.write('docs/l.md', text)
        found = lessons.check_lessons_index(
            self.root, self.cfg({'lessons': {'page': 'docs/l.md'}}))
        self.check_lines([finding for finding in found
                          if finding.tag == 'MALFORMED LESSON'], text, '§1')

    def test_skill_files(self):
        self.write('justfile', 'ok:\n\ttrue\n')
        for tag, body, word, extra in (
                ('UNKNOWN RECIPE', '```\njust zzz\n```\n', 'zzz', {}),
                ('UNKNOWN TAG', '**Needs:** odd-tag\n', 'odd-tag', {}),
                ('MISPLACED LAST-MODIFIED',
                 '_Last modified: 2026-01-01_\n\nend\n', 'modified',
                 {'last-modified': True})):
            with self.subTest(tag=tag):
                text = ('---\nname: a\ndescription: Does a.\n---\n# A\n\n'
                        f'{ODD}\n\n{body}')
                self.write('.agents/skills/a/SKILL.md', text)
                found = skillfiles.check_skill_files(
                    self.root, self.cfg({'skill-files': extra}))
                self.check_lines([finding for finding in found
                                  if finding.tag == tag], text, word)

    def test_fenced_code_is_tracked_across_odd_characters(self):
        text = f'{ODD}\n```\n{ODD}\n```\nafter\n'
        self.assertEqual([(number, kind) for number, _, kind
                          in fences.scan_lines(text)],
                         [(1, fences.TEXT), (2, fences.OPENER),
                          (3, fences.BODY), (4, fences.CLOSER),
                          (5, fences.TEXT)])
        blanked = fences.blank_fences(text)
        self.assertEqual(len(blanked), len(text))
        self.assertTrue(blanked.startswith(ODD))
        self.assertEqual(blanked.count('\n'), text.count('\n'))

    def test_a_pin_names_the_lines_an_editor_shows(self):
        self.write('a.md', f'# T\n\n{ODD}\n\n## Part\n\ntext\n')
        for pin in ({'heading': 'Part'}, {'start': '## Part', 'end': 'text'}):
            lo, hi, lines = pins.resolve(self.root,
                                         {'id': 'p', 'file': 'a.md', **pin})
            self.assertEqual((lo, hi), (5, 7))
            self.assertEqual(lines[lo - 1], '## Part')

    def test_splice_keeps_odd_characters_outside_the_block(self):
        text = f'{ODD}\n<!-- block:b -->\nold\n<!-- /block:b -->\n{ODD}\n'
        lo, hi = markers.scan(text)['b']
        self.assertEqual(markers.splice(text, lo, hi, 'new'),
                         text.replace('old', 'new'))


if __name__ == '__main__':
    unittest.main()

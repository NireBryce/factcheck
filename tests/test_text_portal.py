"""Runs the test cases of the text portal specification against factcheck:
`read` cases against markers.read, `compare` cases against the comparison
the `portals` and `mirrors` checks use, and `fill` cases against the
`fix-portals` fixer.

The specification is https://github.com/NireBryce/text-portal, and
tests/text_portal/ holds a copy of its `cases/`, so that the tests need no
network. source.json there names the commit that the copy is from, and the
hash of each file. To update the copy, take the files from a newer commit,
and write that commit and the new hashes (`sha256sum`) to source.json."""
import contextlib
import hashlib
import io
import json
import pathlib
import unittest

from .helpers import Tree

from factcheck.checks import portals
from factcheck.markers import MarkerError, body, read, trimmed
from factcheck.textfile import split_lines

CASES = pathlib.Path(__file__).resolve().parent / 'text_portal'


def cases(name):
    path = CASES / f'{name}.json'
    return json.loads(path.read_text(encoding='utf-8'))['cases']


def compared(text):
    lines = split_lines(text)
    return body(lines, *trimmed(lines, 1, len(lines)))


class Read(unittest.TestCase):
    def test_cases(self):
        for case in cases('read'):
            with self.subTest(case=case['name']):
                try:
                    found = read(case['text'], case['format'] == 'markdown')
                except MarkerError as error:
                    result = {'error': {'name': error.code,
                                        'line': error.line}}
                else:
                    result = {'portals': [
                        {'name': portal.name, 'first': portal.lo,
                         'last': portal.hi, 'parent': portal.parent,
                         'source': portal.source}
                        for portal in sorted(found.values(),
                                             key=lambda item: item.lo)]}
                expected = {key: case[key] for key in ('error', 'portals')
                            if key in case}
                self.assertEqual(result, expected)


class Compare(unittest.TestCase):
    def test_cases(self):
        for case in cases('compare'):
            with self.subTest(case=case['name']):
                self.assertEqual(compared(case['first'])
                                 == compared(case['second']), case['equal'])


class Fill(Tree):
    def test_cases(self):
        for number, case in enumerate(cases('fill')):
            with self.subTest(case=case['name']):
                suffix = 'md' if case['format'] == 'markdown' else 'sh'
                self.write(f'{number}/page.{suffix}', case['text'])
                page = self.root / f'{number}/page.{suffix}'
                for name, text in case['sources'].items():
                    self.write(f'{number}/library/{name}.{suffix}', text)
                config = self.cfg({'portals': {'dir': f'{number}/library'}})
                with contextlib.redirect_stdout(io.StringIO()) as printed:
                    status = portals.fix_portals(self.root, config, [str(page)])
                self.assertEqual(status, 1 if 'error' in case else 0,
                                 printed.getvalue())
                self.assertEqual(page.read_text(encoding='utf-8'),
                                 case.get('result', case['text']))


class Copies(unittest.TestCase):
    def test_the_copied_files_are_unchanged(self):
        source = json.loads((CASES / 'source.json').read_text(encoding='utf-8'))
        found = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in CASES.glob('*.json') if path.name != 'source.json'}
        self.assertEqual(found, source['sha256'],
                         'change a case in the text-portal repository, and '
                         'copy the files again')


if __name__ == '__main__':
    unittest.main()

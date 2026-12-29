"""Runs the shared test cases of the text portal specification
(spec/text-portals/) against factcheck: `read` cases against
markers.read, `compare` cases against the comparison the `blocks` and
`mirrors` checks use, and `fill` cases against the `fix-blocks` fixer.
Also checks that the case files, their schema and the specification's error
table name the same things, because other programs rely on all three."""
import contextlib
import io
import json
import pathlib
import re
import unittest

from .helpers import Tree

from factcheck.checks import blocks
from factcheck.markers import MarkerError, body, read, trimmed
from factcheck.textfile import split_lines

SPEC = pathlib.Path(__file__).resolve().parents[1] / 'spec' / 'text-portals'
SCHEMA = json.loads((SPEC / 'cases.schema.json').read_text(encoding='utf-8'))
ERRORS = SCHEMA['$defs']['read']['properties']['error']['properties']['name'][
    'enum']


def cases(name):
    path = SPEC / 'cases' / f'{name}.json'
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
                config = self.cfg({'blocks': {'dir': f'{number}/library'}})
                with contextlib.redirect_stdout(io.StringIO()) as printed:
                    status = blocks.fix_blocks(self.root, config, [str(page)])
                self.assertEqual(status, 1 if 'error' in case else 0,
                                 printed.getvalue())
                self.assertEqual(page.read_text(encoding='utf-8'),
                                 case.get('result', case['text']))


class CaseFiles(unittest.TestCase):
    """The standard library has no JSON Schema validator, so this compares
    the keys, which is where a hand-edited case goes wrong."""

    def test_cases_have_the_keys_of_the_schema(self):
        for kind in ('read', 'compare', 'fill'):
            shape = SCHEMA['$defs'][kind]
            for case in cases(kind):
                with self.subTest(kind=kind, case=case['name']):
                    self.assertLessEqual(set(shape['required']), set(case))
                    self.assertLessEqual(set(case), set(shape['properties']))
                    if 'oneOf' in shape:
                        outcomes = {option['required'][0]
                                    for option in shape['oneOf']}
                        self.assertEqual(len(outcomes & set(case)), 1)

    def test_case_names_are_unique(self):
        for kind in ('read', 'compare', 'fill'):
            names = [case['name'] for case in cases(kind)]
            self.assertEqual(len(names), len(set(names)), kind)

    def test_every_error_is_in_the_table_and_has_a_case(self):
        text = (SPEC / 'README.md').read_text(encoding='utf-8')
        section = text.split('## Reading a file')[1].split('\n## ')[0]
        self.assertEqual(sorted(re.findall(r'^\| `([a-z-]+)` \|', section,
                                           re.M)), sorted(ERRORS))
        self.assertEqual({case['error']['name'] for case in cases('read')
                          if 'error' in case}, set(ERRORS))


if __name__ == '__main__':
    unittest.main()

"""The README's "Easy to miss" section names every check that stays off
until its own section sets `enable`, so a new opt-in check is listed
there."""
import pathlib
import unittest

from factcheck import registry

README = pathlib.Path(__file__).resolve().parent.parent / 'README.md'


def opt_in_checks():
    return [name for name, entry in registry.registered()
            if entry.fn.__module__.startswith('factcheck.')
            and 'enable' in (entry.reads or {}).get(name, ())]


def easy_to_miss(text):
    return text.split('\n## Easy to miss\n', 1)[1].split('\n## ', 1)[0]


def missing_from(section):
    return [name for name in opt_in_checks()
            if f'`[{name}] enable = true`' not in section.replace('\n', ' ')]


class EasyToMiss(unittest.TestCase):
    def test_every_opt_in_check_is_listed(self):
        self.assertIn('paths', opt_in_checks())
        self.assertEqual(missing_from(easy_to_miss(README.read_text())), [])

    def test_a_check_that_is_not_listed_is_reported(self):
        section = easy_to_miss(README.read_text())
        self.assertEqual(
            missing_from(section.replace('`[drift] enable = true`', '')),
            ['drift'])

    def test_paraphrase_is_listed(self):
        self.assertIn('`[restatement] paraphrase = true`',
                      easy_to_miss(README.read_text()))


if __name__ == '__main__':
    unittest.main()

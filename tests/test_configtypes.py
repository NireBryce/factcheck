"""configtypes: a setting with the wrong kind of value ends the run with a
sentence that names it and exit status 2, and every form that the book
documents is accepted. The first tests compare the table of kinds with what
the built-in checks and fixers declare, so that a new setting gets a kind."""
import io
import pathlib
import re
import tomllib
import unittest
from fnmatch import fnmatchcase

from factcheck import cli, configtypes, fixers, registry
from factcheck.checks.config_keys import CORE
from factcheck.testing import Tree

BOOK = pathlib.Path(__file__).resolve().parents[1] / 'book' / 'src'
PACKAGE = 'factcheck.'


def declared():
    """{section: {key, ...}} for factcheck itself and what it ships."""
    found = {section: set(keys) for section, keys in CORE.items()}
    reads = [entry.reads for _, entry in registry.registered()
             if entry.fn.__module__.startswith(PACKAGE)]
    reads += [fixers.READS.get(name) for name, fn in fixers.FIXERS.items()
              if fn.__module__.startswith(PACKAGE)]
    for sections in reads:
        for section, keys in (sections or {}).items():
            found.setdefault(section, set()).update(keys)
    return found


class Table(unittest.TestCase):
    def test_every_setting_has_a_kind(self):
        missing = [f'[{section}] {key}'
                   for section, keys in sorted(declared().items())
                   for key in sorted(keys)
                   if configtypes.kind_of(section, key) is None]
        self.assertEqual(missing, [], 'add these to configtypes.SETTINGS')

    def test_every_kind_is_for_a_setting(self):
        known = declared()
        unread = [f'[{section}] {key}'
                  for section, kinds in configtypes.SETTINGS.items()
                  for key in kinds
                  if not any(fnmatchcase(key, pattern)
                             for pattern in known.get(section, ()))
                  and kinds[key] is not configtypes.CHECKED]
        self.assertEqual(unread, [])


class Book(unittest.TestCase):
    def test_every_config_in_the_book_is_accepted(self):
        blocks = 0
        for chapter in sorted(BOOK.glob('*.md')):
            text = chapter.read_text(encoding='utf-8')
            for block in re.findall(r'^```toml\n(.*?)^```', text,
                                    re.M | re.S):
                with self.subTest(chapter=chapter.name, block=block):
                    self.assertEqual(
                        configtypes.problems(tomllib.loads(block)), [])
                blocks += 1
        self.assertGreater(blocks, 5)


class Run(Tree):
    def run_cli(self, config, *args):
        self.write('.agents/factcheck', config)
        out = io.StringIO()
        status = cli.main(['--root', str(self.root), '--format=lines',
                           *(args or ('check',))], out)
        return status, out.getvalue()

    def test_a_scope_that_is_a_string_does_not_pass(self):
        self.write('README.md', '[a](gone.md)\n')
        status, out = self.run_cli('[scopes]\ndocs = "README.md"\n', 'links')
        self.assertEqual(status, 2)
        self.assertIn('[scopes] docs must be a list of strings, not '
                      '"README.md"; did you mean ["README.md"]?', out)
        self.assertEqual(
            self.run_cli('[scopes]\ndocs = ["README.md"]\n', 'links')[0], 1)

    def test_wrong_values_name_the_setting(self):
        for config, wanted in (
                ('[scopes]\nmine = 3\n', '[scopes] mine must be a list'),
                ('[scopes]\ndocs = [3]\n', '[scopes] docs must be a list'),
                ('[checks]\ndisabled = 3\n', '[checks] disabled must be'),
                ('[counts]\nclasses = 3\n', '[counts] classes must be'),
                ('[counts.counters]\ntotal = "3"\n', '[counts] counters'),
                ('[counts.counters]\ntotal = { glob = 3 }\n', 'counters'),
                ('[counts]\nweb-counter = 3\n', '[counts] web-counter'),
                ('[paths]\nenable = "false"\n', 'must be true or false'),
                ('[contents]\nexempt = ["("]\n', 'valid regular'),
                ('[dates]\nline = "Date:"\n', 'contains {date}'),
                ('[lessons]\ndir = "/"\n', 'the name of a directory'),
                ('[commands]\ntree = { file = "x" }\n', '[commands] tree'),
                ('[skill-files]\nmax-lines = true\n', 'a whole number'),
                ('[blocks]\ndir = "x"\n[scopes]\nblocks = "x"\n',
                 '[scopes] portals (once called blocks) must be')):
            with self.subTest(config=config):
                status, out = self.run_cli(config)
                self.assertEqual(status, 2, out)
                self.assertIn(wanted, out)

    def test_every_problem_is_listed(self):
        out = self.run_cli('[scopes]\ndocs = 3\npages = 4\n')[1]
        self.assertEqual(out.count('must be a list of strings'), 2)

    def test_several_review_age_watches_are_a_valid_config(self):
        self.write('README.md', '# P\n\nreviewed 2026-01-01\n')
        watch = "[[review-age]]\npattern = 'reviewed (?P<date>\\S+)'\n"
        status, out = self.run_cli(watch * 2, 'review-age')
        self.assertIn(status, (0, 1), out)
        self.assertNotIn('is not a table', out)
        self.assertIn('[review-age] line',
                      self.run_cli('review-age = 3\n')[1])

    def test_false_where_it_switches_something_off(self):
        for section, key in (('skill-files', 'max-lines'),
                             ('skill-files', 'max-tokens'),
                             ('skill-files', 'needs-cue'),
                             ('docrefs', 'agent-module'),
                             ('no-faces', 'allow-marker')):
            self.assertEqual(
                configtypes.problems({section: {key: False}}), [], key)

    def test_a_tree_of_a_plugin_can_have_options_of_its_own(self):
        for tree, valid in (({'plugin': 'mine', 'depth': 2}, True),
                            ({'file': 'x', 'pattern': '(a)', 'n': 2}, True),
                            ({'plugin': 3}, False), ({'file': 3}, False),
                            ({'depth': 2}, False)):
            found = configtypes.problems({'commands': {'tree': tree}})
            self.assertEqual(found == [], valid, tree)

    def test_what_no_builtin_reads_can_hold_anything(self):
        config = {'mine': 3, 'counts': {'nuon': 3}, 'also': [1]}
        self.assertEqual(configtypes.problems(config), [])


if __name__ == '__main__':
    unittest.main()

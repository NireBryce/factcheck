"""Bundled plugins: registered with the built-ins, run only where
`[plugins] bundled` lists them."""
import io
import pathlib
import subprocess
import unittest

from factcheck import bundled, cli, registry
from factcheck.testing import Tree

BUNDLED_DIR = pathlib.Path(bundled.__file__).parent
# A page every page-convention check reports: two `##` headings and no
# Contents block, no date line.
PAGE = '# P\n\n## A\n\nx\n\n## B\n\ny\n'


def run(*argv):
    out = io.StringIO()
    code = cli.main(list(argv), out=out)
    return code, out.getvalue()


class Package(unittest.TestCase):
    def test_every_module_in_the_package_is_imported(self):
        on_disk = {path.stem for path in BUNDLED_DIR.glob('*.py')
                   if path.stem != '__init__'}
        imported = {name.rsplit('.', 1)[1] for name in
                    {entry.fn.__module__ for _, entry in
                     registry.registered() if entry.bundled}}
        self.assertEqual(on_disk, imported)

    def test_bundled_checks_are_the_expected_ones(self):
        self.assertEqual(sorted(registry.bundled_names()),
                         ['contents', 'dates', 'history', 'lesson-refs', 'lessons-index',
                          'no-faces', 'siblings'])

    def test_each_owned_key_is_read_by_its_plugin(self):
        # OWN_KEYS is written by hand. A key in it that no plugin reads
        # would make `plugins.check_bundled` reject a valid config.
        for name, (section, keys) in bundled.OWN_KEYS.items():
            source = pathlib.Path(registry.CHECKS[name].fn.__code__
                                  .co_filename).read_text()
            for key in keys:
                self.assertIn(f"get('{key}'", source, (name, key))
            self.assertIn(f"section('{section}')", source, name)

    def test_every_module_reading_an_owned_section_is_a_listed_reader(self):
        # A check that reads a bundled plugin's section (or the dates line
        # through dates.line_regex) needs an ALSO_READ_BY entry. Without
        # one, `plugins.check_bundled` rejects a config whose setting that
        # check uses.
        owners = {section: name
                  for name, (section, _) in bundled.OWN_KEYS.items()}
        listed = {}
        for (section, _), readers in bundled.ALSO_READ_BY.items():
            for reader in readers:
                name = reader if isinstance(reader, str) else reader[0]
                listed.setdefault(section, set()).add(name)
        by_file = {}
        for name, entry in registry.CHECKS.items():
            path = pathlib.Path(entry.fn.__code__.co_filename)
            by_file.setdefault(path, set()).add(name)
        for path, names in by_file.items():
            source = path.read_text()
            for section, owner in owners.items():
                reads = (f"section('{section}')" in source
                         or (section == 'dates' and 'line_regex(' in source))
                if not reads or owner in names \
                        or path.name == 'dates.py' and section == 'dates':
                    continue
                self.assertTrue(names & listed.get(section, set()),
                                f"{path.name} reads [{section}] but is not "
                                f"in bundled.ALSO_READ_BY")

    def test_built_ins_are_not_bundled(self):
        for name in ('links', 'anchors', 'drift', 'restatement'):
            self.assertFalse(registry.CHECKS[name].bundled, name)


class Cli(Tree):
    def setUp(self):
        super().setUp()
        # `check` includes checks that read git-tracked files.
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)

    def config(self, text):
        self.write('.agents/factcheck', text)

    def test_check_leaves_out_a_bundled_plugin_that_is_off(self):
        self.write('wiki/page.md', PAGE)
        code, out = run('check', '--root', str(self.root))
        self.assertNotIn('MISSING CONTENTS', out)
        self.assertNotIn('MISSING LAST-MODIFIED', out)
        self.assertEqual(code, 0, out)

    def test_check_runs_a_bundled_plugin_the_config_turns_on(self):
        self.write('wiki/page.md', PAGE)
        self.config('[plugins]\nbundled = ["contents"]\n')
        code, out = run('check', '--root', str(self.root))
        self.assertIn('MISSING CONTENTS', out)
        self.assertNotIn('MISSING LAST-MODIFIED', out)
        self.assertEqual(code, 1, out)

    def test_naming_an_off_plugin_refuses_rather_than_passing(self):
        self.write('wiki/page.md', PAGE)
        code, out = run('dates', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn('[plugins] bundled = ["dates"]', out)

    def test_unknown_bundled_name_exits_2_listing_the_real_ones(self):
        self.config('[plugins]\nbundled = ["contnets"]\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn("'contnets'", out)
        self.assertIn('siblings', out)

    def test_bundled_must_be_a_list_of_strings(self):
        self.config('[plugins]\nbundled = "dates"\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn('list of strings', out)

    def test_skip_and_disabled_accept_an_off_bundled_name(self):
        self.config('[checks]\ndisabled = ["siblings"]\n')
        code, out = run('check', '--root', str(self.root), '--skip=dates')
        self.assertEqual(code, 0, out)

    def test_settings_for_an_off_plugin_exit_2_naming_the_line(self):
        self.config('[contents]\nexempt = ["x"]\n'
                    '[siblings]\nbudget = 0.4\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn('[contents] exempt', out)
        self.assertIn('[plugins] bundled = ["contents", "siblings"]', out)

    def test_dates_scopes_for_an_off_dates_plugin_exit_2(self):
        self.config('[scopes]\nskills = [".agents/skills/*/SKILL.md"]\n'
                    '[dates.scopes]\nskills = "bottom"\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn('[dates] scopes', out)
        self.assertIn('[plugins] bundled = ["dates"]', out)

    def test_settings_are_fine_once_the_plugin_is_on_or_disabled(self):
        self.config('[plugins]\nbundled = ["siblings"]\n'
                    '[checks]\ndisabled = ["contents"]\n'
                    '[contents]\nexempt = ["x"]\n'
                    '[siblings]\nbudget = 0.4\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 0, out)

    def test_a_key_a_built_in_shares_is_fine_while_that_built_in_reads_it(self):
        # drift reads [dates] line; with drift on, the line is no sign
        # that the dates plugin was meant to be on.
        self.config('[drift]\nenable = true\n[dates]\nline = "Updated {date}"\n')
        code, out = run('check', '--root', str(self.root))
        self.assertNotIn('bundled', out)
        self.config('[dates]\nline = "Updated {date}"\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn('[dates] line', out)

    def test_dates_line_is_fine_while_another_reader_is_on(self):
        # skill-files (with last-modified) and the bundled siblings and
        # contents plugins read [dates] line too.
        line = '[dates]\nline = "Updated {date}"\n'
        for other in ('[skill-files]\nlast-modified = true\n',
                      '[plugins]\nbundled = ["siblings"]\n',
                      '[plugins]\nbundled = ["contents"]\n'):
            self.config(line + other)
            code, out = run('check', '--root', str(self.root))
            self.assertNotIn('[dates] line', out, other)

    def test_lessons_page_for_off_plugins_exit_2(self):
        self.config('[lessons]\npage = "README.md"\n')
        code, out = run('check', '--root', str(self.root))
        self.assertEqual(code, 2, out)
        self.assertIn('[lessons] page', out)
        self.assertIn('[plugins] bundled = ["lessons-index"]', out)

    def test_lessons_page_is_fine_while_history_reads_it(self):
        self.config('[plugins]\nbundled = ["history"]\n'
                    '[lessons]\npage = "README.md"\n')
        code, out = run('check', '--root', str(self.root))
        self.assertNotIn('[lessons] page', out)

    def test_checks_listing_says_which_bundled_plugins_are_on(self):
        self.config('[plugins]\nbundled = ["dates"]\n')
        code, out = run('checks', '--root', str(self.root))
        self.assertEqual(code, 0, out)
        lines = out.splitlines()
        self.assertIn('dates  (bundled, on)', lines)
        self.assertIn('contents  (bundled, off)', lines)
        self.assertIn('links', lines)

    def test_help_names_how_to_turn_it_on(self):
        code, out = run('siblings', '--help')
        self.assertEqual(code, 0, out)
        self.assertIn('[plugins] bundled = ["siblings"]', out)

    def test_fix_contents_works_without_the_check_turned_on(self):
        page = self.write('wiki/page.md', PAGE)
        code = cli.main(['fix-contents', '--root', str(self.root),
                         str(page)], out=io.StringIO())
        self.assertEqual(code, 0)
        self.assertIn('## Contents', page.read_text())


if __name__ == '__main__':
    unittest.main()

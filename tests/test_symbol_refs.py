"""symbol-refs: a name beside a path must occur in that file as a whole
word; prose parentheses, missing files, opt-out and opt-in."""
import subprocess

from .helpers import Tree

from factcheck.checks import symbol_refs

ON = {'symbol-refs': {'enable': True}}


class SymbolRefs(Tree):
    def setUp(self):
        super().setUp()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.write('src/pkg/discover.py',
                   'def _safe(x):\n    return x\n\n'
                   'def _id_shaped(x):\n    return x\n\n'
                   'class Finder:\n    def run(self):\n        pass\n')
        self.write('tests/test_discover.py', 'class RedactTest:\n    pass\n')

    def findings(self, doc, data=ON):
        self.write('README.md', doc)
        subprocess.run(['git', '-C', str(self.root), 'add',
                        'src', 'tests', 'README.md'], check=True)
        return symbol_refs.check_symbol_refs(self.root, self.cfg(data))

    def test_names_present_in_the_file_pass(self):
        self.assertEqual(self.findings(
            '`src/pkg/discover.py` (`_safe`, `_id_shaped`)\n'
            '`tests/test_discover.py` (RedactTest)\n'
            '`discover.py` (Finder.run, `_safe()`)\n'), [])

    def test_absent_name_is_a_hard_finding(self):
        findings = self.findings('`src/pkg/discover.py` (`_safe`, `_gone`)\n')
        self.assertEqual([(finding.path, finding.review)
                          for finding in findings],
                         [('README.md:1', False)])
        self.assertIn('`_gone`', findings[0].message)

    def test_whole_word_only(self):
        # `_saf` is a prefix of `_safe`; `Find` a prefix of `Finder`.
        self.assertEqual(
            len(self.findings('`discover.py` (`_saf`, Find)\n')), 2)

    def test_dotted_name_checks_each_part(self):
        self.assertEqual(len(self.findings('`discover.py` (Finder.gone)\n')),
                         1)

    def test_missing_file_is_left_to_paths(self):
        self.assertEqual(self.findings('`src/pkg/gone.py` (`_safe`)\n'), [])

    def test_prose_parentheses_are_not_name_lists(self):
        self.assertEqual(self.findings(
            '`discover.py` (see below)\n'
            '`discover.py` (removed in v2)\n'
            '`discover.py` (`_safe`, 12 lines)\n'), [])

    def test_opt_out_and_fences(self):
        self.assertEqual(self.findings(
            '`discover.py` (`_old`) <!-- symbol-ok: renamed in v2 -->\n'
            '```\n`discover.py` (`_old`)\n```\n'), [])

    def test_a_line_number_after_the_path_is_dropped(self):
        self.assertEqual(len(self.findings(
            '`discover.py:3` (`_safe`, `_gone`)\n')), 1)

    def test_a_parenthesis_naming_a_file_is_not_a_symbol_list(self):
        # A line from a real consumer doc: the parenthesis is a second
        # file, so it is neither split at the dot nor read against the
        # first file.
        self.write('.agents/settings.json', '{}\n')
        self.assertEqual(self.findings(
            "The only reader is for Claude Code's `.agents/settings.json` "
            "(`reader_claude.py`).\n"), [])

    def test_file_extensions_follow_the_paths_exts_config(self):
        data = {'symbol-refs': {'enable': True}, 'paths': {'exts': ['.rs']}}
        self.assertEqual(len(self.findings('`discover.py` (`gone.py`)\n',
                                           data)), 2)
        self.assertEqual(self.findings('`discover.py` (`gone.rs`)\n',
                                       data), [])

    def test_opt_in(self):
        self.assertEqual(self.findings('`discover.py` (`_gone`)\n', {}), [])

    def test_untracked_file_is_not_read(self):
        self.write('untracked.py', 'x = 1\n')
        self.assertEqual(self.findings('`untracked.py` (`_gone`)\n'), [])


QUOTED = {'symbol-refs': {'enable': True, 'quoted': True}}


class QuotedText(Tree):
    def setUp(self):
        super().setUp()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.write('src/pkg/discover.py',
                   'def _safe(x):\n    return x\n\n'
                   'def _id_shaped(x):\n    return x\n')
        self.write('src/pkg/rules.md',
                   '# Rules\n\nSay which rung\nyou reached, never more.\n'
                   '_Sibling reviewed: 2026-01-01 -- why_\n')

    def findings(self, doc, data=QUOTED):
        self.write('README.md', doc)
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True)
        return symbol_refs.check_symbol_refs(self.root, self.cfg(data))

    def test_present_text_passes_across_a_line_wrap(self):
        self.assertEqual(self.findings(
            '`rules.md` ("Say which rung you reached")\n'
            '`rules.md` ("_Sibling reviewed:")\n'), [])

    def test_absent_text_is_a_hard_finding(self):
        found = self.findings('`rules.md` ("Say which rung you got to")\n')
        self.assertEqual([(item.tag, item.path, item.review)
                          for item in found],
                         [('MISSING TEXT', 'README.md:1', False)])
        self.assertIn('"Say which rung you got to"', found[0].message)

    def test_text_and_names_mix_and_commas_stay_inside_quotes(self):
        found = self.findings(
            '`discover.py` (`_safe`, "def _id_shaped", "a, b")\n')
        self.assertEqual([item.message for item in found],
                         ['"a, b" does not occur in `discover.py`'])

    def test_words_beside_a_quote_make_the_parenthesis_prose(self):
        # `see` would otherwise be checked as a name in discover.py.
        for doc in ('`discover.py` (see "def _safe")\n',
                    '`discover.py` ("def _safe" "def _id_shaped")\n',
                    '`discover.py` ("def _safe"x)\n',
                    '`discover.py` ("def _safe", , `_safe`)\n'):
            self.assertEqual(self.findings(doc), [], doc)

    def test_missing_cited_file_is_left_to_paths(self):
        self.assertEqual(self.findings('`gone.md` ("anything")\n'), [])

    def test_findings_follow_the_written_order(self):
        found = self.findings(
            '`discover.py` ("not here", `_absent`, "nor here")\n')
        self.assertEqual([item.tag for item in found],
                         ['MISSING TEXT', 'MISSING SYMBOL', 'MISSING TEXT'])

    def test_quoted_items_are_prose_unless_opted_in(self):
        self.assertEqual(self.findings(
            '`rules.md` ("Say which rung you got to")\n', ON), [])

    def test_opt_out_line_is_skipped(self):
        self.assertEqual(self.findings(
            '`rules.md` ("gone") <!-- symbol-ok: historical -->\n'), [])

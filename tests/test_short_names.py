#!/usr/bin/env python3
"""Fixture test for short_names.py: every kind of one-character name it
exists to catch, and the names it must leave alone.

Run: python3 -m unittest tests.test_short_names
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import short_names  # noqa: E402


def names_in(source):
    return [name for _, name in short_names.find_sites(source)]


class FindSites(unittest.TestCase):
    def test_catches_assignment_loop_and_comprehension_names(self):
        source = (
            "r = 1\n"
            "for p in range(3):\n"
            "    pass\n"
            "values = [m for m in range(3)]\n"
        )
        self.assertEqual(sorted(names_in(source)), ["m", "p", "r"])  # one per name per line

    def test_catches_parameters_and_lambda_parameters(self):
        source = "def run(a, *b, c=1, **d):\n    return lambda e: e\n"
        self.assertEqual(sorted(set(names_in(source))), ["a", "b", "c", "d", "e"])

    def test_catches_except_names(self):
        source = "try:\n    pass\nexcept OSError as e:\n    raise\n"
        self.assertEqual(names_in(source), ["e"])

    def test_catches_function_class_and_import_alias_names(self):
        source = "import json as j\n\n\ndef f():\n    pass\n\n\nclass C:\n    pass\n"
        self.assertEqual(sorted(names_in(source)), ["C", "f", "j"])

    def test_ignores_underscore_and_longer_names(self):
        source = "for _ in range(3):\n    pass\nresult = [item for item in 'ab']\n"
        self.assertEqual(names_in(source), [])

    def test_ignores_letters_in_strings_and_comments(self):
        source = "# r = 1\ntext = 'p = 2'\nf'{text}'\n"
        self.assertEqual(names_in(source), [])

    def test_ignores_attribute_names(self):
        source = "result = point.x + point.y\n"
        self.assertEqual(names_in(source), [])

    def test_catches_names_inside_f_strings(self):
        source = "n = 2\nprint(f'{n}')\n"
        self.assertEqual(names_in(source), ["n", "n"])

    def test_pragma_skips_only_its_line(self):
        source = "x = 1  # short-name: ok\ny = 2\n"
        self.assertEqual(names_in(source), ["y"])

    def test_reports_line_numbers(self):
        self.assertEqual(short_names.find_sites("ok = 1\nr = 2\n"), [(2, "r")])

    def test_syntax_error_propagates(self):
        with self.assertRaises(SyntaxError):
            short_names.find_sites("def (:\n")


class AddedLines(unittest.TestCase):
    def test_reads_new_side_line_ranges(self):
        diff = (
            "diff --git a/one.py b/one.py\n"
            "--- a/one.py\n"
            "+++ b/one.py\n"
            "@@ -3 +3 @@\n"
            "-old = 1\n"
            "+new = 1\n"
            "@@ -9,0 +10,2 @@\n"
            "+added = 1\n"
            "+added_too = 2\n"
            "diff --git a/two.py b/two.py\n"
            "--- a/two.py\n"
            "+++ b/two.py\n"
            "@@ -4,2 +3,0 @@\n"
            "-gone = 1\n"
            "-gone_too = 2\n"
        )
        self.assertEqual(short_names.parse_added_lines(diff),
                         {"one.py": {3, 10, 11}})

    def test_a_deleted_file_adds_no_lines(self):
        diff = ("--- a/gone.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x = 1\n")
        self.assertEqual(short_names.parse_added_lines(diff), {})


class ChangedLineRule(unittest.TestCase):
    """The per-file count misses a line rewritten with its short name kept;
    the changed-line rule reports it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git("init", "-q", "-b", "main")
        (self.root / "code.py").write_text(
            "values = [m for m in range(3)]\ny = 2\n")
        self.commit("base")
        self.git("checkout", "-q", "-b", "feature")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=test",
                        "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", *args],
                       check=True, capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def problems(self, base="main"):
        changed = short_names.changed_lines(self.root, base)
        return short_names.new_line_problems(self.root, changed)

    def test_a_rewritten_line_that_keeps_its_name_is_reported(self):
        (self.root / "code.py").write_text(
            "values = [m for m in range(4)]\ny = 2\n")
        self.commit("edit")
        found = self.problems()
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith("code.py:1: `m`"), found)

    def test_an_untouched_line_is_left_to_the_baseline(self):
        (self.root / "code.py").write_text(
            "values = [m for m in range(3)]\ny = 2\nresult = 3\n")
        self.commit("add a line")
        self.assertEqual(self.problems(), [])

    def test_uncommitted_edits_count(self):
        (self.root / "code.py").write_text(
            "values = [m for m in range(3)]\ny = 3\n")
        found = self.problems()
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith("code.py:2: `y`"), found)

    def test_a_missing_base_is_none(self):
        self.assertIsNone(short_names.changed_lines(self.root, "origin/nope"))


if __name__ == "__main__":
    unittest.main()

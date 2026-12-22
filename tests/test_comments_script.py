"""Fixture tests for scripts/comments.py, which prints the comments and
docstrings of code files so their prose can be read or searched."""
import contextlib
import importlib.util
import io
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts' / 'comments.py'
SPEC = importlib.util.spec_from_file_location('comments', SCRIPT)
comments = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comments)

PYTHON = '''"""Module doc,
second line."""
import os  # trailing comment

VALUE = """not a docstring"""


def run():
    """Function doc."""
    # whole-line comment
    return "# not a comment"


class Box:
    """Class doc."""
'''

SHELL = '''#!/bin/sh
# a comment
echo "# not a comment"  # trailing, left out
  # indented comment
'''


class PythonLines(unittest.TestCase):
    def test_comments_and_docstrings_only(self):
        self.assertEqual(comments.python_lines(PYTHON), [
            (1, '"""Module doc,'),
            (2, 'second line."""'),
            (3, '# trailing comment'),
            (9, '"""Function doc."""'),
            (10, '# whole-line comment'),
            (15, '"""Class doc."""'),
        ])


class ShellLines(unittest.TestCase):
    def test_whole_line_comments_after_the_shebang(self):
        self.assertEqual(comments.shell_lines(SHELL),
                         [(2, '# a comment'), (4, '# indented comment')])


class Main(unittest.TestCase):
    def run_main(self, arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(io.StringIO()):
            status = comments.main(arguments)
        return status, output.getvalue()

    def test_grep_filters_lines_ignoring_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / 'mod.py'
            path.write_text(PYTHON)
            status, output = self.run_main(['--grep', 'WHOLE-LINE', str(path)])
        self.assertEqual(status, 0)
        self.assertEqual(output, f'{path}:10: # whole-line comment\n')

    def test_shebang_decides_the_kind_of_a_file_without_a_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            hook = pathlib.Path(tmp) / 'pre-push'
            hook.write_text(SHELL)
            readme = pathlib.Path(tmp) / 'notes.md'
            readme.write_text('# A heading, not a comment\n')
            self.assertEqual(comments.kind_of(hook), 'shell')
            self.assertIsNone(comments.kind_of(readme))
            _, output = self.run_main([str(hook), str(readme)])
        self.assertEqual(output.splitlines(),
                         [f'{hook}:2: # a comment', f'{hook}:4: # indented comment'])

    def test_grep_without_a_regex_is_a_usage_error(self):
        self.assertEqual(self.run_main(['--grep'])[0], 2)

    def test_bad_regex_exits_2(self):
        self.assertEqual(self.run_main(['--grep', '(', 'scripts'])[0], 2)

    def test_missing_path_exits_2_instead_of_printing_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(pathlib.Path(tmp) / 'no-such-file.py')
            self.assertEqual(self.run_main([missing]), (2, ''))

    def test_directory_outside_git_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp, \
                contextlib.chdir(tmp):
            self.assertEqual(self.run_main(['.']), (2, ''))


if __name__ == '__main__':
    unittest.main()

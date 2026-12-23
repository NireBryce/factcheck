"""scripts/hard_wraps.py: which newlines count as a break inside a
paragraph. WRAPPED is copied from this repository's v0.3.0 release notes
as first published; GitHub rendered a `<br>` for each line listed.

Run: python3 -m unittest tests.test_hard_wraps
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "hard_wraps.py"
sys.path.insert(0, str(SCRIPT.parent))
from hard_wraps import hard_wraps  # noqa: E402

WRAPPED = """\
This release makes a run easier to read in a terminal, gives line numbers
for many more findings, and fixes several runs that ended in a traceback.
It covers PRs #154 to #175.

## Upgrading

- **Pin this release** with `github:NireBryce/factcheck/v0.3.0` as a
  flake input, or `pipx install git+https://github.com/NireBryce/factcheck@v0.3.0`.
- Existing signatures are unchanged.
"""


def numbers(text):
    return [number for number, _ in hard_wraps(text)]


class HardWrapsTest(unittest.TestCase):
    def test_release_notes_wrapped_at_a_column(self):
        self.assertEqual(numbers(WRAPPED), [1, 2, 7])

    def test_crlf_and_quotes(self):
        self.assertEqual(numbers("one\r\ntwo\r\n"), [1])
        self.assertEqual(numbers("> one\n> two\n"), [1])

    def test_number_that_continues_a_paragraph(self):
        self.assertEqual(numbers("It covers PRs up to\n175. More text.\n"),
                         [1])

    def test_breaks_that_are_not_wraps(self):
        for text in (
                "one\n\ntwo\n",
                "# Heading\ntext\n",
                "text\n# Heading\n",
                "text\n- item\n- item\n  - nested\n",
                "1. one\n2. two\n3. three\n",
                "written break  \nnext\n",
                "written break\\\nnext\n",
                "```sh\none\ntwo\n```\n",
                "- item\n\n  ```sh\n  one\n  two\n  ```\n",
                "    code\n    code\n",
                "| a | b |\n|---|---|\n| c | d |\n",
                "<!-- a comment\nover two lines -->\n\ntext\n",
                "<details>\n<summary>More</summary>\n\ntext\n\n</details>\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(hard_wraps(text), [])

    def test_text_after_a_code_block_is_still_checked(self):
        self.assertEqual(numbers("```\nx\n```\none\ntwo\n"), [4])

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.md"
            for text, status in ((WRAPPED, 1), ("one line\n", 0)):
                path.write_text(text)
                result = subprocess.run([sys.executable, str(SCRIPT), path],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, status, result.stderr)


if __name__ == "__main__":
    unittest.main()

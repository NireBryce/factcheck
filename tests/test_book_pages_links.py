"""Fixture tests for scripts/book_pages_links.py, which rewrites the book's
links into the repository to GitHub URLs for the published site."""
import contextlib
import importlib.util
import io
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts' / 'book_pages_links.py'
SPEC = importlib.util.spec_from_file_location('book_pages_links', SCRIPT)
book_pages_links = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(book_pages_links)


class Rewrite(unittest.TestCase):
    def test_repo_link_becomes_a_github_url(self):
        self.assertEqual(
            book_pages_links.rewrite('[r](../../README.md#findings)'),
            f'[r]({book_pages_links.BASE}README.md#findings)')

    def test_chapter_link_is_left_alone(self):
        text = '[w](walkthrough.md) and [o](../other.md)'
        self.assertEqual(book_pages_links.rewrite(text), text)

    def test_base_option_and_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp) / 'src' / 'intro.md'
            page.parent.mkdir()
            page.write_text('[a](../../AGENTS.md)\n')
            with contextlib.redirect_stdout(io.StringIO()) as printed:
                status = book_pages_links.main([tmp, '--base', 'https://x/'])
            self.assertEqual(status, 0)
            self.assertEqual(page.read_text(), '[a](https://x/AGENTS.md)\n')
            self.assertIn('1 file(s)', printed.getvalue())

    def test_no_directory_prints_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(book_pages_links.main([]), 2)

    def test_base_without_a_value_prints_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(book_pages_links.main([tmp, '--base']), 2)


if __name__ == '__main__':
    unittest.main()

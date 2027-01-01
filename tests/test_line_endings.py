"""A fixer keeps the line endings of the file that it rewrites. `read_text`
gives every ending as a line feed, so writing its result back with
`Path.write_text` would rewrite a whole CRLF file."""
import contextlib
import io
import pathlib
import re

from .helpers import Tree

from factcheck.checks import portals
from factcheck.textfile import read_text, write_text

PACKAGE = pathlib.Path(__file__).resolve().parents[1] / 'factcheck'


class WriteText(Tree):
    def rewrite(self, before, change):
        page = self.root / 'page.md'
        page.write_bytes(before)
        write_text(page, change(read_text(page)))
        return page.read_bytes()

    def test_new_lines_end_as_the_line_before_them(self):
        self.assertEqual(
            self.rewrite(b'a\r\nold\r\nb\r\n',
                         lambda text: text.replace('old', '1\n2')),
            b'a\r\n1\r\n2\r\nb\r\n')

    def test_each_unchanged_line_keeps_its_own_ending(self):
        self.assertEqual(
            self.rewrite(b'a\nb\r\nold\nc\r\n',
                         lambda text: text.replace('old', 'new')),
            b'a\nb\r\nnew\r\nc\r\n')

    def test_a_missing_final_line_feed_stays_missing(self):
        self.assertEqual(
            self.rewrite(b'a\r\nold', lambda text: text.replace('old', 'new')),
            b'a\r\nnew')

    def test_blank_lines_in_a_long_file_keep_their_endings(self):
        before = b'x\r\n\n' * 300 + b'old\r\n'
        self.assertEqual(
            self.rewrite(before, lambda text: text.replace('old', 'new')),
            before.replace(b'old\r\n', b'new\n'))

    def test_fix_portals_keeps_them(self):
        self.write('library/a.md', 'new\n')
        page = self.root / 'page.md'
        page.write_bytes(b'x\r\n<!-- block:a -->\r\nold\r\n'
                         b'<!-- /block:a -->\r\n')
        with contextlib.redirect_stdout(io.StringIO()):
            status = portals.fix_portals(
                self.root, self.cfg({'portals': {'dir': 'library'}}),
                [str(page)])
        self.assertEqual(status, 0)
        self.assertEqual(page.read_bytes(),
                         b'x\r\n<!-- block:a -->\r\nnew\r\n'
                         b'<!-- /block:a -->\r\n')


class NoOtherWriter(Tree):
    def test_the_package_writes_documents_through_write_text(self):
        # testing.py writes the files of a test's repository.
        found = [
            path.relative_to(PACKAGE).as_posix()
            for path in PACKAGE.rglob('*.py') if path.name != 'testing.py'
            if re.search(r'\.write_text\(', path.read_text(encoding='utf-8'))]
        self.assertEqual(found, [])

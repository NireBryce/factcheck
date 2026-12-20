"""markers: block markers in markdown and in code comments, fences, the
malformed cases, and the helpers that trim, compare and splice a region.
The markdown fixture is shaped like the consumer page the feature was
written for: a wiki section holding a copy of an AGENTS.md rule."""
import unittest

from factcheck.markers import (MarkerError, body, is_markdown, scan, splice,
                               trimmed)

PAGE = """# Writing style guide

## Plain writing

<!-- block:write-plainly -- copied from AGENTS.md "Write plainly" -->

**Write plainly.** This applies to everything you write here.
- Lead with the instruction or fact, then give the reason in one sentence.

<!-- /block:write-plainly -->

## Read-through
"""


class Scan(unittest.TestCase):
    def test_markdown_block_is_the_lines_between_the_markers(self):
        found = scan(PAGE)
        self.assertEqual(found, {'write-plainly': (6, 9)})

    def test_comment_leaders_of_other_languages(self):
        for leader, closer in (('#', ''), ('//', ''), ('/*', ' */'),
                               (';', ''), ('--', ''), ('<!--', ' -->')):
            with self.subTest(leader=leader):
                text = (f"x\n  {leader} block:b{closer}\ninside\n"
                        f"  {leader} /block:b{closer}\n")
                self.assertEqual(scan(text, markdown=False), {'b': (3, 3)})

    def test_marker_in_a_fence_is_not_a_marker(self):
        text = "```md\n<!-- block:shown -->\n```\nprose\n"
        self.assertEqual(scan(text), {})

    def test_markdown_heading_is_not_a_marker(self):
        text = "# block:notes\n\nprose\n\n## /block:notes\n"
        self.assertEqual(scan(text), {})

    def test_fence_is_ignored_outside_markdown(self):
        text = "```\n# block:b\nx\n# /block:b\n"
        self.assertEqual(scan(text, markdown=False), {'b': (3, 3)})

    def test_name_must_end_at_a_boundary(self):
        # `block:ab` is not `block:a`, and prose mentioning `block:` in a
        # comment that is not a marker line stays prose.
        text = "# block:a\n# /block:ab\n"
        with self.assertRaises(MarkerError):
            scan(text, markdown=False)
        self.assertEqual(scan("text block:a\n", markdown=False), {})

    def test_empty_block(self):
        self.assertEqual(scan("<!-- block:e -->\n<!-- /block:e -->\n"),
                         {'e': (2, 1)})

    def test_malformed_markers(self):
        cases = {
            "<!-- block:a -->\nx\n": 'UNRESOLVED',
            "x\n<!-- /block:a -->\n": 'UNRESOLVED',
            ("<!-- block:a -->\n<!-- /block:a -->\n"
             "<!-- block:a -->\n<!-- /block:a -->\n"): 'AMBIGUOUS',
        }
        for text, tag in cases.items():
            with self.subTest(text=text):
                with self.assertRaises(MarkerError) as ctx:
                    scan(text)
                self.assertEqual(ctx.exception.tag, tag)

    def test_is_markdown(self):
        self.assertTrue(is_markdown('wiki/a.md'))
        self.assertFalse(is_markdown('flake/a.nix'))


class Helpers(unittest.TestCase):
    def test_trimmed_drops_blank_edges(self):
        lines = PAGE.splitlines()
        self.assertEqual(trimmed(lines, 6, 9), (7, 8))

    def test_body_ignores_trailing_whitespace(self):
        self.assertEqual(body(['a  ', 'b'], 1, 2), 'a\nb')

    def test_splice_replaces_and_keeps_the_final_newline(self):
        self.assertEqual(splice("a\nb\nc\n", 2, 2, "B1\nB2"), "a\nB1\nB2\nc\n")
        self.assertEqual(splice("a\nc", 2, 1, "b"), "a\nb\nc")


if __name__ == '__main__':
    unittest.main()

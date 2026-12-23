#!/usr/bin/env python3
"""Finds line breaks inside paragraphs of a PR body or release notes.

  hard_wraps.py <file>

In a markdown file, GitHub joins the lines of a paragraph. In a PR body or
release notes it renders each newline inside a paragraph as `<br>`, so
text wrapped at a column shows ragged lines. This was observed on
2026-12-23 in the `body_html` of this repository's releases and the
`bodyHTML` of its PRs. Text for those two places has to keep each
paragraph and list item on one line.

A break written as such, with two trailing spaces or a backslash at the
end of the line, is not reported. Neither is a newline in a code block,
a table, an HTML block or an HTML comment, or one before a new block such
as a list item or a heading. A newline inside a code span is reported although
GitHub joins it, because rewrapping the paragraph fixes both.

Exit status: 0 nothing found, 1 a wrapped line found, 2 usage error.

`scripts/ship.py pr` and `scripts/ship.py release` import `hard_wraps`
from here.
"""
import re
import sys

FENCE = re.compile(r"(`{3,}(?!.*`)|~{3,})")
HEADING = re.compile(r"#{1,6}(\s|$)")
RULE = re.compile(r"([-*_])(\s*\1){2,}\s*$|=+\s*$|-+\s*$")
BULLET = re.compile(r"[-*+](\s+|$)")
NUMBERED = re.compile(r"(\d{1,9})[.)](\s+|$)")
HTML = re.compile(r"</?[A-Za-z][^>]*>|<!--")
QUOTE = re.compile(r"\s*>\s?")


def hard_wraps(text):
    """[(line number, line)] for each line that the next line continues."""
    # Comments are blanked rather than removed, to keep line numbers.
    text = re.sub(r"<!--.*?-->",
                  lambda comment: "<!---->" + "\n" * comment[0].count("\n"),
                  text.replace("\r\n", "\n"), flags=re.S)
    found = []
    fence = None         # the marker that opened the current code block
    previous = None      # (number, line) of the paragraph line just above
    in_list = False
    in_html = False
    for number, raw in enumerate(text.split("\n"), 1):
        line = QUOTE.sub("", raw) if QUOTE.match(raw) else raw
        content = line.strip()
        marker = FENCE.match(content)
        if fence:
            if (marker and marker[0][0] == fence[0]
                    and len(marker[0]) >= len(fence)
                    and content == marker[0]):
                fence = None
            continue
        if not content:
            previous, in_html = None, False
            continue
        if marker:
            fence, previous = marker[0], None
            continue
        if in_html:
            continue
        indent = len(line) - len(line.lstrip())
        if previous is None and indent >= 4 and not in_list:
            continue     # indented code
        if HTML.match(content) and previous is None:
            in_html = not content.startswith("<!--")
            continue
        if (HEADING.match(content) or RULE.match(content)
                or content.startswith("|")):
            previous = None
            in_list = in_list and indent > 0
            continue
        numbered = NUMBERED.match(content)
        # CommonMark lets a numbered item interrupt a paragraph only when
        # its number is 1; inside a list, any number starts the next item.
        if BULLET.match(content) or (numbered and (
                previous is None or in_list or numbered[1] == "1")):
            in_list = True
        elif previous:
            before = previous[1]
            if not before.endswith(("  ", "\\")):
                found.append((previous[0], before.strip()))
        elif indent == 0:
            in_list = False
        previous = (number, line)
    return found


def main(argv):
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as body:
            found = hard_wraps(body.read())
    except OSError as error:
        print(f"can't read {argv[0]}: {error}", file=sys.stderr)
        return 2
    for number, line in found:
        print(f"{argv[0]}:{number}: {line}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

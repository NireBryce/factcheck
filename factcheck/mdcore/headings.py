"""Heading iteration that skips lines inside fenced code blocks."""
import re

from . import fences
from ..textfile import split_lines

HEADING = re.compile(r'^(#{1,6})\s+(.+?)\s*$')


def iter_headings(text):
    """Yields (level, raw_heading_text) for every ATX heading line (`#`
    through `######` at the start of the line), in document order. Lines
    inside fenced code blocks are skipped, so a shell comment such as
    `# or, one-off:` in a ```sh block is not read as a heading. The text
    is the markdown source: inline markup and any closing `#`s are kept.
    Setext headings (text underlined with `===` or `---`) and headings
    indented 1-3 spaces are not found."""
    for _, line, in_fence in fences.iter_lines(text):
        if in_fence:
            continue
        match = HEADING.match(line)
        if match:
            yield len(match.group(1)), match.group(2)


def first_section(text):
    """The text of the page's first line that starts with `## `, other
    than `## Contents`, or None. Unlike iter_headings, this does not skip
    fenced code blocks."""
    for line in split_lines(text):
        if line.startswith('## ') and line[3:].strip() != 'Contents':
            return line[3:].strip()
    return None

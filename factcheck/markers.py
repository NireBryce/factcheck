"""Marked blocks: regions of a file delimited by two marker comments.

    <!-- block:write-plainly -->
    ...the block's text...
    <!-- /block:write-plainly -->

A marker is a comment line, so it does not show in rendered markdown and
has no effect in code. It can use any common comment leader, so the same
block can be marked in markdown, Python, shell, TOML, Nix, C or SQL: the
line, leading whitespace stripped, starts with one of `<!--`, `#`, `//`,
`/*`, `;` or `--`, then `block:<name>` (start) or `/block:<name>` (end).
Text after the name on the same line is a note for readers, as in
`<!-- block:write-plainly -- copied from AGENTS.md -->`. A name is letters,
digits, `_`, `.` and `-`.

In a markdown file only the `<!--` form is a marker, because `# block:x`
there is a heading, and a marker inside a fenced code block is not a
marker, so a page can show the syntax. Other files have no fences.

A block's text is the lines strictly between its two markers. A name
appears at most once per file. A start with no end, an end with no start,
or a name used twice is a MarkerError, because guessing the range could
compare or rewrite the wrong lines.

The `block` pin selector (factcheck/pins.py) and the `mirrors` check
(factcheck/checks/mirrors.py) resolve regions through `scan`.
"""
import re

from .mdcore import fences
from .textfile import split_lines

MARKER = re.compile(
    r'^\s*(?:<!--|#|//|/\*|;|--)\s*(?P<end>/)?block:(?P<name>[\w.-]+)'
    r'(?=\s|-->|\*/|$)')
MARKDOWN_MARKER = re.compile(
    r'^\s*<!--\s*(?P<end>/)?block:(?P<name>[\w.-]+)(?=\s|-->|$)')

MARKDOWN_SUFFIXES = ('.md', '.markdown')


class MarkerError(ValueError):
    """Malformed markers. `tag` is AMBIGUOUS for a name used twice and
    UNRESOLVED otherwise, matching the pin findings that wrap it."""

    def __init__(self, message, tag='UNRESOLVED'):
        super().__init__(message)
        self.tag = tag


def is_markdown(path):
    return str(path).lower().endswith(MARKDOWN_SUFFIXES)


def _lines_with_fences(text, markdown):
    if markdown:
        yield from fences.iter_lines(text)
    else:
        for lineno, line in enumerate(split_lines(text), 1):
            yield lineno, line, False


def scan(text, markdown=True):
    """{name: (lo, hi)}: the 1-based, inclusive line range of each block's
    text, markers excluded. An empty block has lo == hi + 1. Raises
    MarkerError on malformed markers."""
    pattern = MARKDOWN_MARKER if markdown else MARKER
    open_at, found = {}, {}
    for lineno, line, fenced in _lines_with_fences(text, markdown):
        if fenced:
            continue
        match = pattern.match(line)
        if not match:
            continue
        name = match.group('name')
        if match.group('end'):
            if name not in open_at:
                raise MarkerError(f"line {lineno}: end marker for block "
                                  f"{name!r} has no start marker before it")
            found[name] = (open_at.pop(name) + 1, lineno - 1)
        else:
            if name in open_at or name in found:
                raise MarkerError(f"line {lineno}: block {name!r} starts a "
                                  f"second time; a name appears once per "
                                  f"file", 'AMBIGUOUS')
            open_at[name] = lineno
    for name, lineno in open_at.items():
        raise MarkerError(f"line {lineno}: block {name!r} has no end marker "
                          f"(/block:{name})")
    return found


def trimmed(lines, lo, hi):
    """(lo, hi) with blank lines at either edge dropped, so the blank line
    that separates a block from its markers or a section from the next
    heading does not count as content. May return lo == hi + 1."""
    while lo <= hi and not lines[lo - 1].strip():
        lo += 1
    while hi >= lo and not lines[hi - 1].strip():
        hi -= 1
    return lo, hi


def body(lines, lo, hi):
    """The text of lines lo..hi, trailing whitespace stripped per line: the
    form two regions are compared in."""
    return '\n'.join(line.rstrip() for line in lines[lo - 1:hi])


def splice(text, lo, hi, new_body):
    """`text` with lines lo..hi replaced by `new_body`. lo == hi + 1
    inserts before line lo. The file's final newline is kept. Every range
    that ends after line lo is out of date afterwards, also that of a block
    around this one, so read it again with `scan`."""
    lines = split_lines(text)
    new_lines = new_body.split('\n') if new_body else []
    out = lines[:lo - 1] + new_lines + lines[hi:]
    return '\n'.join(out) + ('\n' if text.endswith('\n') else '')

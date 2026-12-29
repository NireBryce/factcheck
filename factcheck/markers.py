"""Text portals: regions of a file delimited by two marker comments.

    <!-- block:write-plainly -- from .agents/blocks/write-plainly.md -->
    ...the portal's text...
    <!-- /block:write-plainly -->

https://github.com/NireBryce/text-portal defines the format, and this
module follows version 1 of it. That repository has test cases for any
program that reads or fills portals; tests/test_text_portal.py runs a copy
of them against this module and the `fix-portals` fixer. A change here that
makes one of them fail breaks the format for other programs, so it needs a
new version of the specification.

The keyword in a marker is `block`. The specification has it, so that the
markers from before the name "text portal" stay valid.

`read` gives everything the markers say. `scan` gives only the line ranges,
which is all that the `portal` pin selector (factcheck/pins.py), the
`mirrors` check (factcheck/checks/mirrors.py) and most plugins need.
"""
import re
from typing import NamedTuple

from .mdcore import fences
from .textfile import split_lines

# A marker line up to its name. The name is what follows the colon, so
# `# block: some prose` is an ordinary comment.
MARKER = re.compile(
    r'[ \t]*(?P<leader><!--|#|//|/\*|;|--)[ \t]*(?P<end>/)?block:')
CLOSERS = {'<!--': '-->', '/*': '*/'}

# Letters and digits are ASCII, so that every program agrees on them.
_PART = r'[A-Za-z0-9_](?:[A-Za-z0-9_-]*[A-Za-z0-9_])?'
NAME = re.compile(rf'{_PART}(?:\.{_PART})*')
FIELD = re.compile(r'(?P<key>[a-z][a-z0-9-]*)="(?P<value>[^"]*)"(?=[ \t]|$)')
SOURCE_NOTE = re.compile(r'--[ \t]+from[ \t]+(?P<path>[^ \t;]+)[ \t]*(?:;|$)')

MARKDOWN_SUFFIXES = ('.md', '.markdown')


class MarkerError(ValueError):
    """Malformed markers. `code` is the error's name in the specification
    and `line` the line it is at. `tag` is AMBIGUOUS for a name used twice
    and UNRESOLVED otherwise, matching the pin findings that wrap it."""

    def __init__(self, message, tag='UNRESOLVED', code=None, line=None):
        super().__init__(message)
        self.tag = tag
        self.code = code
        self.line = line


class Portal(NamedTuple):
    """One portal. Its text is the 1-based, inclusive lines lo..hi, markers
    excluded; an empty portal has lo == hi + 1. `parent` is the name of the
    innermost portal around it, and `source` the path its opening marker
    names; each is None when there is none."""
    name: str
    lo: int
    hi: int
    parent: str | None
    source: str | None


def is_markdown(path):
    return str(path).lower().endswith(MARKDOWN_SUFFIXES)


def _lines_with_fences(text, markdown):
    if markdown:
        yield from fences.iter_lines(text)
    else:
        for lineno, line in enumerate(split_lines(text), 1):
            yield lineno, line, False


def _error(line, code, message, tag='UNRESOLVED'):
    return MarkerError(f"line {line}: {message}", tag, code, line)


def _marker(lineno, line, markdown):
    """(name, is_end, rest) when `line` is a marker, otherwise None. `rest`
    is the text after the name, up to the end of the comment."""
    match = MARKER.match(line)
    if not match or (markdown and match.group('leader') != '<!--'):
        return None
    rest = line[match.end():]
    closer = CLOSERS.get(match.group('leader'))
    if closer:
        rest = rest.partition(closer)[0]
    name = re.match(r'[^ \t]*', rest).group()
    if not name:
        return None
    if not NAME.fullmatch(name):
        raise _error(lineno, 'bad-name',
                     f"{name!r} is not a valid portal name; a name is ASCII "
                     f"letters, digits, `_`, `-` and `.`, and each part "
                     f"between dots starts and ends with a letter, a digit "
                     f"or `_`")
    return name, bool(match.group('end')), rest[len(name):].strip(' \t')


def _source(lineno, name, rest):
    """The path that the text after the name gives, or None."""
    fields = {}
    while match := FIELD.match(rest):
        key = match.group('key')
        if key in fields:
            raise _error(lineno, 'bad-field',
                         f"portal {name!r} has the field {key!r} twice")
        fields[key] = match.group('value')
        rest = rest[match.end():].lstrip(' \t')
    if rest.startswith('source=') or fields.get('source') == '':
        raise _error(lineno, 'bad-field',
                     f"portal {name!r}: write the source as "
                     f"source=\"path/to/file\"")
    note = SOURCE_NOTE.match(rest)
    noted = note.group('path') if note else None
    source = fields.get('source', noted)
    if noted and source != noted:
        raise _error(lineno, 'conflicting-source',
                     f"portal {name!r} names two sources, {source!r} and "
                     f"{noted!r}")
    return source


def read(text, markdown=True):
    """{name: Portal}, in the order of their end markers. Raises
    MarkerError at the first error, reading from the top."""
    open_at, found = {}, {}
    for lineno, line, fenced in _lines_with_fences(text, markdown):
        marker = None if fenced else _marker(lineno, line, markdown)
        if marker is None:
            continue
        name, is_end, rest = marker
        if not is_end:
            if name in open_at or name in found:
                raise _error(lineno, 'duplicate-name',
                             f"portal {name!r} starts a second time; a name "
                             f"appears once per file", 'AMBIGUOUS')
            # The parent is settled at the end marker: a portal that is open
            # here and ends before this one overlaps it.
            open_at[name] = (lineno, _source(lineno, name, rest))
            continue
        if name not in open_at:
            raise _error(lineno, 'end-without-start',
                         f"end marker for portal {name!r} has no start "
                         f"marker before it")
        start, source = open_at.pop(name)
        for other in found.values():
            if other.lo - 1 < start <= other.hi + 1:
                raise _error(lineno, 'overlap',
                             f"portal {name!r} starts inside portal "
                             f"{other.name!r} and ends after it; put one "
                             f"inside the other, or one after the other")
        around = [outer for outer, (line_of, _) in open_at.items()
                  if line_of < start]
        found[name] = Portal(name, start + 1, lineno - 1,
                             around[-1] if around else None, source)
    for name, (lineno, _) in open_at.items():
        raise _error(lineno, 'start-without-end',
                     f"portal {name!r} has no end marker (/block:{name})")
    return found


def scan(text, markdown=True):
    """{name: (lo, hi)}: the 1-based, inclusive line range of each portal's
    text, markers excluded. An empty portal has lo == hi + 1. Raises
    MarkerError on malformed markers."""
    return {name: (portal.lo, portal.hi)
            for name, portal in read(text, markdown).items()}


def trimmed(lines, lo, hi):
    """(lo, hi) with blank lines at either edge dropped, so the blank line
    that separates a portal from its markers or a section from the next
    heading does not count as content. May return lo == hi + 1."""
    while lo <= hi and not lines[lo - 1].strip(' \t'):
        lo += 1
    while hi >= lo and not lines[hi - 1].strip(' \t'):
        hi -= 1
    return lo, hi


def body(lines, lo, hi):
    """The text of lines lo..hi, with the spaces and tabs at the end of each
    line removed: the form two regions are compared in."""
    return '\n'.join(line.rstrip(' \t') for line in lines[lo - 1:hi])


def splice(text, lo, hi, new_body):
    """`text` with lines lo..hi replaced by `new_body`. lo == hi + 1
    inserts before line lo. The file's final newline is kept. Every range
    that ends after line lo is out of date afterwards, also that of a portal
    around this one, so read it again with `scan`."""
    lines = split_lines(text)
    new_lines = new_body.split('\n') if new_body else []
    out = lines[:lo - 1] + new_lines + lines[hi:]
    return '\n'.join(out) + ('\n' if text.endswith('\n') else '')

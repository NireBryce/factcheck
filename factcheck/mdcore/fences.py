"""One definition of "inside a fenced code block".

Every check that skips or reads fenced code goes through this module, so
all of them agree on where a fence opens and closes. (The nixos-configs
scripts factcheck replaced each had their own fence rules, and they
disagreed.)

The rules are CommonMark's, applied line by line. Container blocks are
not parsed, so a fence inside a blockquote (`> ```) or a list item
indented 4 or more spaces is not recognized:

- A fence opens on a line indented at most 3 spaces that starts with 3 or
  more backticks or tildes. A backtick fence's info string may not itself
  contain a backtick, so ```` ```foo``` bar ```` is inline code, not a
  fence.
- It closes on a line indented at most 3 spaces made of the SAME
  character, at least as many as the opener, and nothing else but
  whitespace. A shorter run, or the other character, is content, so a
  4-backtick block can show a 3-backtick one.
- An unclosed fence runs to the end of the text.
"""
import re

from ..textfile import split_lines

OPEN = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
CLOSE = re.compile(r'^ {0,3}(`{3,}|~{3,})[ \t]*$')

# What a line is, relative to the fences around it.
TEXT, OPENER, BODY, CLOSER = 'text', 'open', 'body', 'close'


def scan_lines(text):
    """Yields (lineno, line, kind) for each line of `text`, lineno from 1.
    `kind` is TEXT outside a fence, OPENER for the line that opens one,
    BODY inside it, CLOSER for the line that closes it."""
    fence = None  # (char, length) of the open fence
    for lineno, line in enumerate(split_lines(text), 1):
        if fence is None:
            match = OPEN.match(line)
            if match and not (match.group(1)[0] == '`'
                              and '`' in match.group(2)):
                fence = (match.group(1)[0], len(match.group(1)))
                yield lineno, line, OPENER
            else:
                yield lineno, line, TEXT
            continue
        match = CLOSE.match(line)
        if (match and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= fence[1]):
            fence = None
            yield lineno, line, CLOSER
        else:
            yield lineno, line, BODY


def iter_lines(text):
    """Yields (lineno, line, in_fence); the fence's own opening and closing
    lines count as in the fence."""
    for lineno, line, kind in scan_lines(text):
        yield lineno, line, kind != TEXT


def blank_fences(text):
    """`text` with every fenced line, the opening and closing lines
    included, replaced by spaces. Newlines are kept, so line numbers and
    character offsets still index the original."""
    out = []
    kinds = {lineno: kind for lineno, _, kind in scan_lines(text)}
    for lineno, line in enumerate(split_lines(text, keepends=True), 1):
        if kinds.get(lineno, TEXT) == TEXT:
            out.append(line)
        else:
            out.append(re.sub(r'[^\r\n]', ' ', line))
    return ''.join(out)

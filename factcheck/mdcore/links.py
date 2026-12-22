"""Markdown link-target parsing.

A link inside code is not a link: GitHub renders ``[t](x.md)`` in a code
span, and every line of a fenced block, as literal text. So link
matching runs on `prose(text)`, which blanks both while keeping every
offset and line number, never on the raw text.
"""
import re

from . import fences

# `[text](target)` -- the target only; `text` isn't checked against anything.
MD_LINK = re.compile(r'\[[^\]]*\]\(([^)]+)\)')

# A code span, CommonMark's way: a run of N backticks, then content, then a
# run of exactly N backticks (a longer or shorter run inside is content).
# The content may wrap a line but not cross a blank line, which ends the
# paragraph. A backslash-escaped backtick opens nothing.
CODE_SPAN = re.compile(
    r'(?<![`\\])(?P<run>`+)(?!`)(?P<body>(?:(?!\n[ \t]*\n).)+?)'
    r'(?<!`)(?P=run)(?!`)', re.S)


def _blank(match):
    return re.sub(r'[^\n]', ' ', match.group(0))


def prose(text):
    """`text` with fenced blocks and inline code spans blanked to spaces,
    newlines kept, so offsets and line numbers still index the original."""
    return CODE_SPAN.sub(_blank, fences.blank_fences(text))


def link_targets(text):
    """Match objects for every inline link `[text](target)` outside code;
    group(1) is the target, which may still carry a title (see
    `destination`). Images (`![alt](src)`) match too. Reference links
    (`[text][ref]`) are not matched, and a target that contains `)` is cut
    at the first one."""
    return MD_LINK.finditer(prose(text))


def destination(target):
    """The link destination in a `(...)` target, without its title.
    CommonMark's link destination is either `<...>`, which may contain
    spaces, or a run of characters with no space in it; a title
    (`"..."` or `'...'`) follows after whitespace. So `b.md "B page"` is
    the file `b.md` with the title `B page`."""
    target = target.strip()
    if target.startswith('<'):
        end = target.find('>')
        return target[1:end] if end > 0 else target
    return target.split(maxsplit=1)[0] if target else target

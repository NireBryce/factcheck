"""Pins: named regions of a file, found by their text or heading, so a
reference to one stays correct when an edit moves lines. The `pins` check
is in checks/pins.py; this module resolves pins for it, the pin tools and
the `mirrors` check.

A pin is one entry of the `[[pins]]` array in the config file: an `id`,
a repo-relative `file`, and exactly one selector -- a 1-based `line`; a
`start` (and optional `end`) pair of literal substrings matched per
line; a `heading`, optionally disambiguated by `level`, naming the
section to resolve; or a `portal`, naming a region between two marker
comments (factcheck/markers.py), which resolves to the lines between the
markers. `block` is the old name of that selector, and still works. An optional `contains` is a substring the resolved
region must hold, so a selector that now resolves to different text is
reported instead of passing.

With a pin, a test or tool outside factcheck can refer to a region of a doc
without a line number, which any edit above it would make wrong (issue
#22). `factcheck pin-gen` resolves a selector against today's file and
prints the pin's TOML, or appends it to the config with `--write`.
`factcheck pin-show` prints where every pin resolves today. The `pins`
check reports a hard finding for a pin that does not resolve or whose
`contains` text is gone.

A `start`, `end` or `heading` that matches more than one line is an
AMBIGUOUS PIN. If the pin took the first match, a duplicate line added
above the pinned one would move the pin without any finding.
"""
from . import markers
from .mdcore import fences
from .mdcore.headings import HEADING
from .textfile import NotText, read_text, split_lines

SELECTOR_KEYS = ('line', 'start', 'heading', 'portal', 'block')
PIN_KEYS = {'id', 'file', 'contains', 'level', 'end', *SELECTOR_KEYS}


class PinError(ValueError):
    """A pin that cannot be interpreted or resolved. `tag` is the finding
    the pins check reports: BAD PIN for a malformed `[[pins]]` table,
    UNKNOWN PIN FILE for a file that cannot be opened, AMBIGUOUS PIN for a
    selector or portal name that matches more than one place, and
    UNRESOLVED PIN for anything else, such as a selector that matches
    nothing. The CLI pin tools exit 2 on it."""

    def __init__(self, message, tag='UNRESOLVED PIN'):
        super().__init__(message)
        self.tag = tag


def parse_pin(pin, where):
    """Returns `pin`, one `[[pins]]` table, after checking that its keys
    are known, that it has an `id` and a `file`, and that it has exactly
    one selector. Otherwise raises PinError (BAD PIN) naming `where`."""
    if not isinstance(pin, dict):
        raise PinError(f"{where}: not a [[pins]] table", 'BAD PIN')
    unknown = sorted(set(pin) - PIN_KEYS)
    if unknown:
        raise PinError(f"{where}: unknown key(s): {', '.join(unknown)}",
                       'BAD PIN')
    for key in ('id', 'file'):
        if not isinstance(pin.get(key), str) or not pin[key]:
            raise PinError(f"{where}: {key} must be a non-empty string",
                           'BAD PIN')
    where = f"pin {pin['id']!r}"
    present = [selector for selector in SELECTOR_KEYS if selector in pin]
    if len(present) != 1:
        raise PinError(f"{where}: exactly one of line/start/heading/portal "
                       f"is required (got {present or 'none'})", 'BAD PIN')
    if 'end' in pin and 'start' not in pin:
        raise PinError(f"{where}: end needs start", 'BAD PIN')
    if 'level' in pin and 'heading' not in pin:
        raise PinError(f"{where}: level needs heading", 'BAD PIN')
    for key in ('line', 'level'):
        value = pin.get(key)
        is_integer = isinstance(value, int) and not isinstance(value, bool)
        if key in pin and not is_integer:
            raise PinError(f"{where}: {key} must be an integer", 'BAD PIN')
    for key in ('start', 'end', 'contains', 'portal', 'block'):
        if key in pin and (not isinstance(pin[key], str) or not pin[key]):
            raise PinError(f"{where}: {key} must be a non-empty string",
                           'BAD PIN')
    if 'line' in pin and pin['line'] < 1:
        raise PinError(f"{where}: line must be >= 1", 'BAD PIN')
    if 'level' in pin and not 1 <= pin['level'] <= 6:
        raise PinError(f"{where}: level must be 1..6", 'BAD PIN')
    return pin


def parse(pins):
    """The `[[pins]]` tables, after checking that each is valid and no id
    repeats."""
    out, seen = [], set()
    for index, pin in enumerate(pins or []):
        pin = parse_pin(pin, f"[[pins]] #{index + 1}")
        if pin['id'] in seen:
            raise PinError(f"duplicate pin id {pin['id']!r}", 'BAD PIN')
        seen.add(pin['id'])
        out.append(pin)
    return out


def resolve(root, pin, text=None):
    """(lo, hi, lines) for the pin's selector: its first and last line,
    1-based and inclusive, and the file's lines. Raises PinError saying why
    the selector doesn't resolve. For an empty `portal`, lo is hi + 1. Lines
    inside fenced code are not headings, so a `# comment` in a ```sh block
    does not match a `heading` selector. A caller that passes `text` has
    it resolved in place of the file's contents."""
    path = root / pin['file']
    if text is None:
        try:
            text = read_text(path)
        except OSError as os_error:
            raise PinError(f"{pin['file']}: {os_error.strerror or os_error}",
                           'UNKNOWN PIN FILE')
        except NotText:
            raise PinError(f"{pin['file']}: not UTF-8 text") from None
    lines = split_lines(text)
    if 'line' in pin:
        lo, hi = _line_span(pin, lines)
    elif 'portal' in pin or 'block' in pin:
        lo, hi = _portal_span(pin, text, markers.is_markdown(path))
    elif 'start' in pin:
        lo, hi = _start_span(pin, lines)
    else:
        lo, hi = _heading_span(pin, text, len(lines))
    return lo, hi, lines


# Each function below returns the (lo, hi) of one kind of selector, or
# raises PinError.

def _line_span(pin, lines):
    if pin['line'] > len(lines):
        raise PinError(f"{pin['file']}: line {pin['line']} of a "
                       f"{len(lines)}-line file")
    return pin['line'], pin['line']


def _portal_span(pin, text, markdown):
    name = pin['portal'] if 'portal' in pin else pin['block']
    try:
        found = markers.scan(text, markdown)
    except markers.MarkerError as error:
        raise PinError(f"{pin['file']}: {error}", f"{error.tag} PIN")
    if name not in found:
        raise PinError(f"{pin['file']}: no portal {name!r} "
                       f"(no `block:{name}` marker line)")
    return found[name]


def _start_span(pin, lines):
    lo = _only_match(pin, 'start', lines)
    hi = _only_match(pin, 'end', lines, after=lo) if 'end' in pin else lo
    return lo, hi


def _only_match(pin, key, lines, after=0):
    """The number of the one line after line `after` that contains the
    pin's `key` text. Raises PinError when no line or several do."""
    hits = [number for number, line in enumerate(lines[after:], after + 1)
            if pin[key] in line]
    where = f" after {after}" if after else ''
    if not hits:
        raise PinError(f"{pin['file']}: {key} {pin[key]!r} matches no "
                       f"line{where}")
    if len(hits) > 1:
        raise PinError(f"{pin['file']}: {key} {pin[key]!r} matches "
                       f"{len(hits)} lines{where} "
                       f"(first {hits[0]}, last {hits[-1]})",
                       'AMBIGUOUS PIN')
    return hits[0]


def _heading_span(pin, text, line_count):
    """The section under the pin's heading: from the heading line to the
    line before the next heading of the same or a higher level."""
    want, level = pin['heading'], pin.get('level')
    headings = _headings(text)
    matches = [(number, depth) for number, depth, title in headings
               if title == want and level in (None, depth)]
    label = f"heading {want!r}" + (f" at level {level}" if level else '')
    if not matches:
        raise PinError(f"{pin['file']}: no {label}")
    if len(matches) > 1:
        raise PinError(f"{pin['file']}: {len(matches)} {label} lines "
                       f"(first {matches[0][0]}) -- set level",
                       'AMBIGUOUS PIN')
    lo, own_depth = matches[0]
    next_heading = next(
        (number for number, depth, _ in headings
         if number > lo and depth <= own_depth), line_count + 1)
    return lo, next_heading - 1


def _headings(text):
    """[(line number, level, title)] for each heading outside fenced
    code."""
    found = []
    for number, line, fenced in fences.iter_lines(text):
        match = None if fenced else HEADING.match(line)
        if match:
            found.append((number, len(match.group(1)),
                          match.group(2).strip()))
    return found


def span_text(lines, lo, hi):
    """The pinned region's text, for a contains check or a preview."""
    return '\n'.join(lines[lo - 1:hi])

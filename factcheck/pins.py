"""Pins: named regions of a file, found by their text or heading, so a
reference to one stays correct when an edit moves lines. The `pins` check
is in checks/pins.py; this module resolves pins for it, the pin tools and
the `mirrors` check.

A pin is one entry of the `[[pins]]` array in the config file: an `id`,
a repo-relative `file`, and exactly one selector -- a 1-based `line`; a
`start` (and optional `end`) pair of literal substrings matched per
line; a `heading`, optionally disambiguated by `level`, naming the
section to resolve; or a `block`, naming a region between two marker
comments (factcheck/markers.py), which resolves to the lines between the
markers. An optional `contains` is a substring the resolved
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
from .textfile import NotText, read_text

SELECTOR_KEYS = ('line', 'start', 'heading', 'block')
PIN_KEYS = {'id', 'file', 'contains', 'level', 'end', *SELECTOR_KEYS}


class PinError(ValueError):
    """A pin that cannot be interpreted or resolved. `tag` is the finding
    the pins check reports: BAD PIN for a malformed `[[pins]]` table,
    UNKNOWN PIN FILE for a file that cannot be opened, AMBIGUOUS PIN for a
    selector or block name that matches more than one place, and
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
        raise PinError(f"{where}: exactly one of line/start/heading/block "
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
    for key in ('start', 'end', 'contains', 'block'):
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


def resolve(root, pin):
    """(lo, hi, lines) for the pin's selector: its first and last line,
    1-based and inclusive, and the file's lines. Raises PinError saying why
    the selector doesn't resolve. For an empty `block`, lo is hi + 1. Lines
    inside fenced code are not headings, so a `# comment` in a ```sh block
    does not match a `heading` selector."""
    path = root / pin['file']
    try:
        text = read_text(path)
    except OSError as os_error:
        raise PinError(f"{pin['file']}: {os_error.strerror or os_error}",
                       'UNKNOWN PIN FILE')
    except NotText:
        raise PinError(f"{pin['file']}: not UTF-8 text") from None
    lines = text.splitlines()

    if 'line' in pin:
        if pin['line'] > len(lines):
            raise PinError(f"{pin['file']}: line {pin['line']} of a "
                           f"{len(lines)}-line file")
        return pin['line'], pin['line'], lines

    if 'block' in pin:
        try:
            found = markers.scan(text, markers.is_markdown(path))
        except markers.MarkerError as error:
            raise PinError(f"{pin['file']}: {error}", f"{error.tag} PIN")
        if pin['block'] not in found:
            raise PinError(f"{pin['file']}: no block {pin['block']!r} "
                           f"(no `block:{pin['block']}` marker line)")
        lo, hi = found[pin['block']]
        return lo, hi, lines

    if 'start' in pin:
        hits = [number for number, text_line in enumerate(lines, 1)
                if pin['start'] in text_line]
        if not hits:
            raise PinError(f"{pin['file']}: start {pin['start']!r} "
                           f"matches no line")
        if len(hits) > 1:
            raise PinError(f"{pin['file']}: start {pin['start']!r} "
                           f"matches {len(hits)} lines "
                           f"(first {hits[0]}, last {hits[-1]})",
                           'AMBIGUOUS PIN')
        lo = hits[0]
        if 'end' not in pin:
            return lo, lo, lines
        after = [number for number, text_line in enumerate(lines[lo:], lo + 1)
                 if pin['end'] in text_line]
        if not after:
            raise PinError(f"{pin['file']}: end {pin['end']!r} matches "
                           f"no line after {lo}")
        if len(after) > 1:
            raise PinError(f"{pin['file']}: end {pin['end']!r} matches "
                           f"{len(after)} lines after {lo} "
                           f"(first {after[0]}, last {after[-1]})",
                           'AMBIGUOUS PIN')
        return lo, after[0], lines

    want, level = pin['heading'], pin.get('level')
    matches = []
    for no, line, fenced in fences.iter_lines(text):
        if fenced:
            continue
        match = HEADING.match(line)
        if (match and match.group(2).strip() == want
                and level in (None, len(match.group(1)))):
            matches.append((no, len(match.group(1))))
    label = f"heading {want!r}" + (f" at level {level}" if level else '')
    if not matches:
        raise PinError(f"{pin['file']}: no {label}")
    if len(matches) > 1:
        raise PinError(f"{pin['file']}: {len(matches)} {label} lines "
                       f"(first {matches[0][0]}) -- set level",
                       'AMBIGUOUS PIN')
    lo, lvl = matches[0]
    hi = len(lines)
    for no, line, fenced in fences.iter_lines(text):
        if fenced or no <= lo:
            continue
        match = HEADING.match(line)
        if match and len(match.group(1)) <= lvl:
            hi = no - 1
            break
    return lo, hi, lines


def span_text(lines, lo, hi):
    """The pinned region's text, for a contains check or a preview."""
    return '\n'.join(lines[lo - 1:hi])

"""mirrors: each configured `[[mirrors]]` target region holds the same text
as its source region, so a section copied from one file into another (an
AGENTS.md rule repeated on a wiki page) is reported when it stops matching
its original.

A mirror names two regions with pin selectors (factcheck/pins.py): a
`source`, which is the original, and a `target`, which must match it.
Usually both are text portals (factcheck/markers.py), because a portal's
boundaries are explicit and survive edits around it. The regions are
compared with blank lines at their edges dropped and trailing whitespace
ignored. `factcheck fix-mirrors <id|all>...` copies each named source over
its target, and a leading `dry-run` word prints what it would copy; the
check never writes.
"""
from ..findings import Finding
from ..fixers import fixer
from ..markers import body, is_markdown, splice, trimmed
from ..pins import PinError, parse_pin, resolve
from ..registry import check
from ..textfile import read_text, write_text

MIRROR_KEYS = {'id', 'source', 'target'}
SIDES = ('source', 'target')


class MirrorError(ValueError):
    """A `[[mirrors]]` table that cannot be read; reported as BAD MIRROR."""


def parse(entries):
    """The `[[mirrors]]` tables, after checking that each is valid and no
    id repeats. Each side becomes a pin dict, so `pins.parse_pin` validates
    it and `pins.resolve` finds its lines."""
    if isinstance(entries, dict):
        if not entries:
            return []
        raise MirrorError("mirrors must be an array of tables "
                          "([[mirrors]]), not a [mirrors] table")
    out, seen = [], set()
    for index, entry in enumerate(entries or [], 1):
        where = f"[[mirrors]] #{index}"
        if not isinstance(entry, dict):
            raise MirrorError(f"{where}: not a table")
        unknown = sorted(set(entry) - MIRROR_KEYS)
        if unknown:
            raise MirrorError(f"{where}: unknown key(s): {', '.join(unknown)}")
        mirror_id = entry.get('id')
        if not isinstance(mirror_id, str) or not mirror_id:
            raise MirrorError(f"{where}: id must be a non-empty string")
        if mirror_id == 'all':
            raise MirrorError(f"{where}: id 'all' is reserved for "
                              f"`fix-mirrors all`")
        if mirror_id == 'dry-run':
            raise MirrorError(f"{where}: id 'dry-run' is reserved for "
                              f"`fix-mirrors dry-run`")
        if mirror_id in seen:
            raise MirrorError(f"duplicate mirror id {mirror_id!r}")
        seen.add(mirror_id)
        mirror = {'id': mirror_id}
        for side in SIDES:
            selector = entry.get(side)
            if not isinstance(selector, dict):
                raise MirrorError(f"mirror {mirror_id!r}: {side} must be a "
                                  f"table with file and one selector")
            if 'id' in selector:
                raise MirrorError(f"mirror {mirror_id!r}: {side} takes no id")
            try:
                mirror[side] = parse_pin(
                    {'id': f"{mirror_id}.{side}", **selector},
                    f"mirror {mirror_id!r} {side}")
            except PinError as error:
                raise MirrorError(str(error)) from error
        out.append(mirror)
    return out


def _region(root, pin, pending=None):
    """(lines, lo, hi) of the pin's region with blank edges dropped. `pending`
    maps a path to the text a dry run would have written there."""
    text = (pending or {}).get((root / pin['file']).resolve())
    lo, hi, lines = resolve(root, pin, text)
    lo, hi = trimmed(lines, lo, hi)
    return lines, lo, hi


def first_difference(source, target):
    """(line, column, source line, target line) of the first difference,
    both 1-based within the regions; a missing line is ''."""
    source_lines, target_lines = source.split('\n'), target.split('\n')
    for offset in range(max(len(source_lines), len(target_lines))):
        left = source_lines[offset] if offset < len(source_lines) else ''
        right = target_lines[offset] if offset < len(target_lines) else ''
        if left != right:
            column = next((index for index, (one, two)
                           in enumerate(zip(left, right)) if one != two),
                          min(len(left), len(right)))
            return offset + 1, column + 1, left, right
    return None


def around(text, column, width=50):
    """Up to `width` characters of `text` starting a little before 1-based
    `column`, marked with '...' where cut, so two lines that share a long
    prefix show where they differ."""
    start = max(0, column - 1 - 15)
    piece = text[start:start + width]
    return (('...' if start else '') + piece
            + ('...' if start + width < len(text) else ''))


def compare(root, mirror, pending=None):
    """None when the target matches its source; otherwise a Finding."""
    regions = {}
    for side in SIDES:
        pin = mirror[side]
        try:
            regions[side] = _region(root, pin, pending)
        except PinError as error:
            message = str(error)
            prefix = f"{pin['file']}: "
            if message.startswith(prefix):
                message = message[len(prefix):]
            return Finding(error.tag.replace('PIN', 'MIRROR'), pin['file'],
                           f"mirror {mirror['id']!r} {side}: {message}")
    source_lines, source_lo, source_hi = regions['source']
    target_lines, target_lo, target_hi = regions['target']
    source_text = body(source_lines, source_lo, source_hi)
    target_text = body(target_lines, target_lo, target_hi)
    if source_text == target_text:
        return None
    offset, column, left, right = first_difference(source_text,
                                                    target_text)
    return Finding(
        'MIRROR DRIFT', mirror['target']['file'],
        f"mirror {mirror['id']!r}: lines {target_lo}-{target_hi} differ from "
        f"{mirror['source']['file']}:{source_lo}-{source_hi}, first at region "
        f"line {offset} column {column} (source "
        f"{around(left, column)!r}, target {around(right, column)!r}); "
        f"edit the source, then run `factcheck fix-mirrors "
        f"{mirror['id']}`")


@check('mirrors', order=106,
       reads={'mirrors': ('*',)})
def check_mirrors(root, cfg):
    """Reports nothing when no mirrors are configured."""
    try:
        mirrors = parse(cfg.section('mirrors'))
    except MirrorError as error:
        return [Finding('BAD MIRROR', str(cfg.source or 'config'),
                        str(error))]
    return [finding for mirror in mirrors
            if (finding := compare(root, mirror)) is not None]


USAGE = "usage: factcheck fix-mirrors [dry-run] <id|all> [id ...]\n"


@fixer('fix-mirrors', usage=USAGE)
def fix_mirrors(root, cfg, ids):
    """Copies each named mirror's source region over its target region
    (`all` names every mirror); the `mirrors` check only reports. A leading
    `dry-run` word prints what it would copy and writes nothing. Prints
    each target it rewrote; exits 1 when a named mirror is unknown or does
    not resolve, 2 on a bad config."""
    ids = list(ids)
    dry_run = ids[0] == 'dry-run'
    if not dry_run and 'dry-run' in ids:
        # A misplaced word must not turn a preview into a write.
        print(USAGE, end='')
        return 2
    if dry_run:
        ids = ids[1:]
        if not ids:
            print(USAGE, end='')
            return 2
    try:
        mirrors = parse(cfg.section('mirrors'))
    except MirrorError as error:
        print(f"fix-mirrors: {error}")
        return 2
    by_id = {mirror['id']: mirror for mirror in mirrors}
    wanted = list(by_id) if 'all' in ids else ids
    # A dry run keeps what it would write, so that a later mirror that copies
    # from an earlier target previews what the real run would copy.
    status, pending = 0, {}
    for mirror_id in wanted:
        mirror = by_id.get(mirror_id)
        if mirror is None:
            print(f"fix-mirrors: no mirror {mirror_id!r} "
                  f"(configured: {', '.join(by_id) or 'none'})")
            status = 1
            continue
        finding = compare(root, mirror, pending)
        if finding is None:
            continue
        if finding.tag != 'MIRROR DRIFT':
            print(finding)
            status = 1
            continue
        source_lines, source_lo, source_hi = _region(root, mirror['source'],
                                                   pending)
        new_body = body(source_lines, source_lo, source_hi)
        target_path = root / mirror['target']['file']
        target_lines, target_lo, target_hi = _region(root, mirror['target'],
                                                   pending)
        if target_lo > target_hi and is_markdown(target_path):
            # An empty target portal: keep a blank line on each side so the
            # copied markdown does not run into the marker lines.
            new_body = f"\n{new_body}\n"
        key = target_path.resolve()
        text = pending[key] if key in pending else read_text(target_path)
        spliced = splice(text, target_lo, target_hi, new_body)
        if dry_run:
            pending[key] = spliced
        else:
            write_text(target_path, spliced)
        print(f"{'would update' if dry_run else 'updated'}  "
              f"{mirror['target']['file']} (mirror {mirror_id!r})")
        if dry_run:
            print(new_body.strip('\n'))
    return status

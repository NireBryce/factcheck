"""Generated regions: tables a repo can derive from its own facts, written
between marker comments on the pages that carry them. A region is kept
current by regenerating it and checking that the committed copy matches,
instead of by finding drift and editing it by hand.

A region is delimited in the markdown by two comment lines:

    <!-- generated:<name> -- <where its facts come from> -->
    ...table...
    <!-- /generated -->

Everything between them is rewritten on a write run, the start marker's
note included. Hand-written columns (prose nobody can derive -- a role
description, a "who imports this" note) are preserved per row, matched by
the row's key cell. A new row's hand cells start empty, and the
`generated` check reports each as an EMPTY HAND CELL finding until
someone fills it in. A disappeared row's
hand text is reported on the write run so nothing vanishes silently.

Region definitions come from the `REGIONS` registry here: core ships the
engine, plugins ship the regions (they encode the repo's own facts --
roster files, module trees). The `generated` check wraps `run`; the
`fix-generated` fixer is the write half, calling it with `write=True`.
"""
import re

from . import capabilities
from .mdcore import fences
from .textfile import read_text

START = re.compile(r'(?m)^<!-- generated:([\w-]+)\b[^\n]*-->[ \t]*$')
END = '<!-- /generated -->'
REGION = re.compile(
    r'(?ms)^<!-- generated:(?P<name>[\w-]+)\b[^\n]*?-->[ \t]*\n'
    r'(?P<body>.*?)^<!-- /generated -->[ \t]*$')
END_LINE = re.compile(r'(?m)^<!-- /generated -->[ \t]*$')
CELL_SPLIT = re.compile(r'(?<!\\)\|')

# name -> Region
REGIONS = {}


def _origin(region):
    """The module and qualified name of the function that renders
    `region`: what tells a plugin loaded again (the same function) from a
    second plugin taking the name (a different one)."""
    fn = getattr(region, 'body_fn', None) or region.rows_fn
    return fn.__module__, fn.__qualname__


def register(region):
    """Registers a Region or Block under its name and returns it. A
    region whose rendering function has the same module and qualified
    name replaces the old entry, so a plugin loaded again updates it.
    Raises AssertionError when a different function takes a name that is
    already registered, as `registry.check` does for checks."""
    old = REGIONS.get(region.name)
    if old is not None and _origin(old) != _origin(region):
        raise AssertionError(f"region {region.name!r} registered twice")
    REGIONS[region.name] = region
    return region


class GenError(Exception):
    """A source the generator needs is missing or unreadable -- reported
    as a finding rather than rendering a table from half the facts."""


def render_table(headers, rows):
    lines = ['| ' + ' | '.join(headers) + ' |', '|' + '---|' * len(headers)]
    lines += ['| ' + ' | '.join(row) + ' |' for row in rows]
    return '\n'.join(lines)


def parse_table(body):
    """[{header: cell}, ...] for the first markdown table in `body`; [] if
    there is none (a region being adopted for the first time). Raises
    GenError for a row whose cell count differs from the header's."""
    lines = [line.strip() for line in body.splitlines()
             if line.strip().startswith('|')]
    if len(lines) < 2:
        return []

    def split(line):
        return [cell.strip() for cell in CELL_SPLIT.split(line.strip('|'))]
    headers = split(lines[0])
    rows = []
    for line in lines[2:]:
        cells = split(line)
        if len(cells) != len(headers):
            # zip() would drop the extra cells, and with them the hand
            # text the next write run is about to carry over.
            raise GenError(
                f"a table row has {len(cells)} cells, the header has "
                f"{len(headers)} -- a literal `|` in a cell is written "
                f"`\\|`: {line[:60]}")
        rows.append(dict(zip(headers, cells)))
    return rows


def _same_key(row_id, cell):
    """Does an existing row's key cell belong to `row_id`? The cell itself,
    or the id as a whole word-ish token in it, so a re-rendered key cell (a
    link target that changed, say) still finds its old hand-written
    cells. A token may contain dots, so a file name such as `build.sh`
    matches the cell `` `scripts/build.sh` ``; a sentence's final dot is
    not part of a token."""
    if cell == row_id:
        return True
    tokens = set(re.findall(r'[\w-]+', cell))
    tokens.update(token.rstrip('.') for token in re.findall(r'[\w.-]+', cell))
    return row_id in tokens


class Region:
    """One generated table, written between the markers of the region
    called `name` on `page` (a repo-relative posix path). `source` is a
    short description of where the facts come from; it appears in the
    marker note and in findings. `headers` are the table's columns in
    order. `key` is the column whose cell identifies a row, used to match
    an old row to a new one. `rows_fn(root)` yields (row_id,
    {header: cell}) for the derived columns, in display order. `hand`
    names the hand-written columns, carried over from the existing table.
    `needs` names capabilities the row source requires: where one is
    unavailable, the region is skipped with a REVIEW finding instead of
    failing the run, so a machine without the generator's tool still
    checks everything else. `tool_name` is the command the marker names
    as the regenerator; a plugin taking over regions another tool used to
    write passes that tool's name, so the existing marker lines do not
    change."""

    def __init__(self, name, page, source, headers, key, hand, rows_fn,
                 needs=(), tool_name='factcheck'):
        self.name, self.page, self.source = name, str(page), source
        self.headers, self.key, self.hand = headers, key, hand
        self.rows_fn, self.needs = rows_fn, tuple(needs)
        self.tool_name = tool_name

    def marker(self):
        note = (f'from {self.source}, by {self.tool_name}; change the '
                f'source, not this table')
        if self.hand:
            note += '. Hand-written, kept per row: ' + ', '.join(self.hand)
        return f'<!-- generated:{self.name} -- {note} -->'

    def render(self, root, old_body):
        """Returns (text, empty, dropped): the region's new text from start
        marker through end marker; [(row_id, column)] for each empty
        hand-written cell; and the old rows, as {header: cell} dicts, that
        no new row matched. `old_body` is the text now between the markers.
        Raises GenError when it holds a malformed table."""
        old = parse_table(old_body)
        out, empty, used = [], [], set()
        for row_id, cells in self.rows_fn(root):
            prev = next((index for index, row in enumerate(old)
                         if index not in used
                         and _same_key(row_id, row.get(self.key, ''))), None)
            if prev is not None:
                used.add(prev)
            for col in self.hand:
                cells[col] = old[prev].get(col, '') if prev is not None else ''
                if not cells[col]:
                    empty.append((row_id, col))
            out.append([cells[header] for header in self.headers])
        dropped = [row for index, row in enumerate(old) if index not in used]
        text = (self.marker() + '\n\n'
                + render_table(self.headers, out) + '\n\n' + END)
        return text, empty, dropped


class Block(Region):
    """A generated region that is not a table: `body_fn(root)` is the whole
    text, rewritten as a unit. No hand-written cells, so no dropped
    rows."""

    def __init__(self, name, page, source, body_fn, needs=(),
                 tool_name='factcheck'):
        super().__init__(name, page, source, [], None, [], None, needs,
                         tool_name)
        self.body_fn = body_fn

    def render(self, root, old_body):
        return (self.marker() + '\n\n' + self.body_fn(root) + '\n\n' + END,
                [], [])


def _unfenced(text):
    """Text with every fenced line blanked, length kept -- a marker shown
    as an example inside a fence is not a region, and offsets still index
    the original."""
    return fences.blank_fences(text)


def run(root, pages, write):
    """Walks `pages` (a file list, typically the `pages` scope) for regions.
    Returns (findings as Finding, notes) -- findings are what `check`
    fails on; notes are what a write run reports (dropped rows' hand
    text). With `write`, stale regions are rewritten in place."""
    from .findings import Finding
    findings, notes, seen = [], [], {}
    for page in pages:
        text = read_text(page)
        rel = page.relative_to(root).as_posix()
        scan = _unfenced(text)
        starts = START.findall(scan)
        ends = len(END_LINE.findall(scan))
        regions = list(REGION.finditer(scan))
        if len(starts) != len(regions) or ends != len(regions):
            findings.append(Finding(
                'BROKEN REGION', rel,
                f"{len(starts)} generated start marker(s), {ends} end "
                f"marker(s), {len(regions)} well-formed region(s) -- every "
                f"`<!-- generated:<name> ... -->` line needs its own "
                f"`{END}`"))
        new_text, pos = [], 0
        for match in regions:
            name = match.group('name')
            seen.setdefault(name, []).append(rel)
            region = REGIONS.get(name)
            if region is None:
                findings.append(Finding(
                    'UNKNOWN REGION', rel,
                    f"'generated:{name}' is not a registered region "
                    f"({', '.join(sorted(REGIONS)) or 'none registered'})"))
                continue
            if missing := [need for need in region.needs
                           if not capabilities.available(need)]:
                findings.append(Finding(
                    'REGION NEEDS', rel,
                    f"region '{name}' needs {missing[0]}, unavailable here "
                    f"-- everything else still checked", review=True))
                continue
            try:
                fresh, empty, dropped = region.render(
                    root, text[match.start('body'):match.end('body')])
            except GenError as error:
                findings.append(Finding(
                    'GEN ERROR', rel, f"region '{name}': {error}"))
                continue
            for row_id, col in empty:
                findings.append(Finding(
                    'EMPTY HAND CELL', rel,
                    f"region '{name}' row '{row_id}' has no {col} -- it is "
                    f"hand-written; fill it in (the generated columns come "
                    f"from {region.source})"))
            if fresh != text[match.start():match.end()]:
                if write:
                    for row in dropped:
                        if not any(row.get(column) for column in region.hand):
                            continue  # nothing hand-written was lost
                        kept = {column: row.get(column, '')
                                for column in region.hand}
                        notes.append(
                            f"dropped  {rel}: region '{name}' row "
                            f"{row.get(region.key, '?')!r} (no longer in "
                            f"{region.source}); its hand cells were "
                            f"{kept}")
                    new_text.append(text[pos:match.start()] + fresh)
                    pos = match.end()
                else:
                    findings.append(Finding(
                        'STALE GENERATED', rel,
                        f"region '{name}' does not match {region.source} -- "
                        f"regenerate (edit the source, not the region)"))
        if write and new_text:
            page.write_text(''.join(new_text) + text[pos:])
            notes.append(f"updated  {rel}")
    for name, region in REGIONS.items():
        where = seen.get(name, [])
        if region.page not in where:
            findings.append(Finding(
                'MISSING REGION', region.page,
                f"no 'generated:{name}' region -- its table is gone, moved, "
                f"or lost its markers, so nothing keeps it current"))
        if len(where) != len(set(where)):
            repeated = {rel for rel in where if where.count(rel) > 1}
            findings.append(Finding(
                'DUPLICATE REGION', name,
                f"'generated:{name}' appears more than once on one page: "
                f"{sorted(repeated)}"))
    return findings, notes

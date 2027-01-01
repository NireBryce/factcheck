"""Generated regions: tables that a program writes from the repo's own
files, between marker comments on a page. The `generated` check regenerates
each region and reports a committed copy that differs.

A region is delimited in the markdown by two comment lines:

    <!-- generated:<name> -- <where its facts come from> -->
    ...table...
    <!-- /generated -->

Everything between them is rewritten on a write run, the start marker's
note included. A table can also have hand-written columns, for text no
program can derive, such as a description of a host's role. A write run
keeps their cells, matching old rows to new ones by the key cell. A new
row's hand cells start empty, and the `generated` check reports each as an
EMPTY HAND CELL finding until someone fills it in. When a row is dropped,
the write run prints its hand-written text so someone can reuse it.

Region definitions come from the `REGIONS` registry here: this module holds
the engine, and plugins define the regions, because each region reads files
that belong to one repo. The `generated` check calls `run` with
`write=False`, and the `fix-generated` fixer calls it with `write=True`.
"""
import re

from . import capabilities
from .findings import Finding
from .mdcore import fences
from .textfile import read_text, split_lines, write_text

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
    """The module and qualified name of the function that renders `region`.
    `register` compares them to tell a plugin that was loaded again from a
    second plugin that uses the same region name."""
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
    """A source the generator needs is missing or unreadable. `run` reports
    it as a finding instead of writing an incomplete table."""


def render_table(headers, rows):
    lines = ['| ' + ' | '.join(headers) + ' |', '|' + '---|' * len(headers)]
    lines += ['| ' + ' | '.join(row) + ' |' for row in rows]
    return '\n'.join(lines)


def parse_table(body):
    """[{header: cell}, ...] for the first markdown table in `body`; [] if
    there is none (a region being adopted for the first time). Raises
    GenError for a row whose cell count differs from the header's."""
    lines = [line.strip() for line in split_lines(body)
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
    """True when an existing row's key cell belongs to `row_id`: the cell
    is the id, or contains it as a whole token. So a row keeps its
    hand-written cells when its key cell is rendered differently, for
    example with a new link target. A token may contain dots, so a file
    name such as `build.sh` matches the cell `` `scripts/build.sh` ``; a
    sentence's final dot is not part of a token."""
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
    text, rewritten as a unit. It has no hand-written cells and no rows to
    drop."""

    def __init__(self, name, page, source, body_fn, needs=(),
                 tool_name='factcheck'):
        super().__init__(name, page, source, [], None, [], None, needs,
                         tool_name)
        self.body_fn = body_fn

    def render(self, root, old_body):
        return (self.marker() + '\n\n' + self.body_fn(root) + '\n\n' + END,
                [], [])


def _unfenced(text):
    """`text` with every fenced line blanked, because a marker shown as an
    example inside a fence is not a region. The length is kept, so offsets
    still index the original."""
    return fences.blank_fences(text)


def run(root, pages, write, dry_run=False):
    """Walks `pages` (a file list, typically the `pages` scope) for regions.
    Returns (findings, notes). `notes` are lines a write run prints: the
    pages it updated and the hand-written text of dropped rows. With
    `write`, stale regions are rewritten in place. `dry_run` prints the
    notes a write run would, with each stale region's new text, and
    writes nothing."""
    findings, notes, pages_of = [], [], {}
    for page in pages:
        rel = page.relative_to(root).as_posix()
        page_findings, page_notes, names = _run_page(root, page, rel,
                                                     write or dry_run, dry_run)
        findings += page_findings
        notes += page_notes
        for name in names:
            pages_of.setdefault(name, []).append(rel)
    findings += _placement_findings(pages_of)
    return findings, notes


def _run_page(root, page, rel, write, dry_run=False):
    """(findings, notes, [name of each region on the page]) for one page,
    `rel` in findings. With `write`, rewrites its stale regions; `dry_run`
    collects the same notes and the regions' new text without writing."""
    text = read_text(page)
    scan = _unfenced(text)
    matches = list(REGION.finditer(scan))
    findings, notes = _marker_findings(scan, rel, len(matches)), []
    new_text, pos, region_texts = [], 0, []
    for match in matches:
        name = match.group('name')
        region, problem = _usable_region(name, rel)
        if problem:
            findings.append(problem)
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
        if fresh == text[match.start():match.end()]:
            continue
        if write:
            notes += _dropped_notes(region, dropped, rel, dry_run)
            new_text.append(text[pos:match.start()] + fresh)
            pos = match.end()
            if dry_run:
                region_texts.append(fresh)
        else:
            findings.append(Finding(
                'STALE GENERATED', rel,
                f"region '{name}' does not match {region.source} -- "
                f"regenerate (edit the source, not the region)"))
    if new_text:
        if not dry_run:
            write_text(page, ''.join(new_text) + text[pos:])
        notes.append(f"{'would update' if dry_run else 'updated'}  {rel}")
        notes += region_texts
    return findings, notes, [match.group('name') for match in matches]


def _marker_findings(scan, rel, well_formed):
    """[BROKEN REGION] when the page has a start or end marker that is not
    part of one of its `well_formed` regions, else []."""
    starts = len(START.findall(scan))
    ends = len(END_LINE.findall(scan))
    if starts == ends == well_formed:
        return []
    return [Finding(
        'BROKEN REGION', rel,
        f"{starts} generated start marker(s), {ends} end "
        f"marker(s), {well_formed} well-formed region(s) -- every "
        f"`<!-- generated:<name> ... -->` line needs its own "
        f"`{END}`")]


def _usable_region(name, rel):
    """(region, None) for a registered region that can be rendered on this
    machine, or (None, a finding saying why it can't)."""
    region = REGIONS.get(name)
    if region is None:
        return None, Finding(
            'UNKNOWN REGION', rel,
            f"'generated:{name}' is not a registered region "
            f"({', '.join(sorted(REGIONS)) or 'none registered'})")
    missing = [need for need in region.needs
               if not capabilities.available(need)]
    if missing:
        return None, Finding(
            'REGION NEEDS', rel,
            f"region '{name}' needs {missing[0]}, unavailable here "
            f"-- everything else still checked", review=True)
    return region, None


def _dropped_notes(region, dropped, rel, dry_run=False):
    """A note for each dropped row that had hand-written text, with that
    text in it."""
    notes = []
    for row in dropped:
        kept = {column: row.get(column, '') for column in region.hand}
        if any(kept.values()):
            notes.append(
                f"{'would drop' if dry_run else 'dropped'}  {rel}: "
                f"region '{region.name}' row "
                f"{row.get(region.key, '?')!r} (no longer in "
                f"{region.source}); its hand cells were {kept}")
    return notes


def _placement_findings(pages_of):
    """Findings for a registered region that is not on its page, or is on
    one page twice. `pages_of` maps each region name to the pages it is on,
    with a page listed once per copy."""
    findings = []
    for name, region in REGIONS.items():
        where = pages_of.get(name, [])
        if region.page not in where:
            findings.append(Finding(
                'MISSING REGION', region.page,
                f"no 'generated:{name}' region -- its table is gone, moved, "
                f"or lost its markers, so nothing keeps it current"))
        repeated = {rel for rel in where if where.count(rel) > 1}
        if repeated:
            findings.append(Finding(
                'DUPLICATE REGION', name,
                f"'generated:{name}' appears more than once on one page: "
                f"{sorted(repeated)}"))
    return findings

"""dates: every page in the pages scope carries its `_Last modified:` line
right after the title, in exactly the configured format, and the date isn't
in the future. `[dates] exempt` takes path regexes for pages in that scope
that carry no date line (a README or agent instructions sharing the scope
with a wiki), as `[contents] exempt` does for Contents blocks.

`[dates.scopes]` maps scope names to where the line sits: `top` (right
after the title, the default for `pages`) or `bottom` (the last non-blank
line, for files such as skills that keep the date out of their opening
lines). A scope it does not list is not checked, except `pages`, which is
checked at `top`.

This is the presence-and-shape half of the convention -- extractable and
mechanical. It is NOT a claim that the date is still accurate: telling
whether a page's *content* has moved on since that date needs a human
reading the diff, which is what the siblings staleness guard is for."""
import datetime
import re

from ..findings import Finding
from ..registry import check
from ..textfile import read_text

DEFAULT_LINE = '_Last modified: {date}_'
DATE = r'(\d{4}-\d{2}-\d{2})'
POSITIONS = ('top', 'bottom')


def line_regex(cfg):
    """The configured line template as a whole-line regex; `{date}` in the
    template is where the YYYY-MM-DD group goes. Anchored to the whole
    line: a stray trailing word or missing underscore is exactly the kind
    of drift the check exists to catch."""
    tpl = cfg.section('dates').get('line', DEFAULT_LINE)
    return re.compile('^' + re.escape(tpl).replace(re.escape('{date}'), DATE)
                      + r'\s*$')


def parse_date(text):
    """A YYYY-MM-DD string as a date, or None when it names no real day
    (`2026-02-30`): the line regex accepts the shape, not the calendar."""
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def last_modified(text, rx):
    """The page's date, or None -- for a page without the line, or one
    whose date isn't a real day. `check_dates` is what reports either;
    this just can't compare without a date."""
    for line in text.splitlines()[:6]:
        m = rx.match(line)
        if m:
            return parse_date(m.group(1))
    return None


def _scope_positions(cfg):
    """The scopes to check, each with its position, plus findings for a
    position that isn't `top` or `bottom` and for a scope `[scopes]` does
    not define (an undefined scope would fall back to every markdown
    file)."""
    positions = {'pages': 'top'}
    positions.update(cfg.section('dates').get('scopes', {}))
    defined = cfg.data.get('scopes', {})
    findings = []
    checked = {}
    for name, position in positions.items():
        if position not in POSITIONS:
            findings.append(Finding(
                'DATES CONFIG', f'[dates.scopes] {name}',
                f"position '{position}' is not one of {list(POSITIONS)}"))
            continue
        if name != 'pages' and name not in defined:
            findings.append(Finding(
                'DATES CONFIG', f'[dates.scopes] {name}',
                f"'{name}' is not a scope defined under [scopes]"))
            continue
        checked[name] = position
    return checked, findings


def _top_line(lines):
    """The first non-blank line after the title, or None. A file with no
    title line has nothing to anchor the position against, so it returns
    False and the caller skips it."""
    if not lines or not lines[0].startswith('# '):
        return False
    index = 1
    while index < len(lines) and lines[index].strip() == '':
        index += 1
    return lines[index] if index < len(lines) else None


def _bottom_line(lines):
    """The last non-blank line, or False for an empty file."""
    for line in reversed(lines):
        if line.strip():
            return line
    return False


@check('dates', order=110,
       reads={'dates': ('line', 'scopes', 'exempt')})
def check_dates(root, cfg):
    """A page whose only heading is the title itself still needs the line --
    there's no exemption for a short page. A `top` file with no title line
    is skipped: there's nothing to anchor the position against. A file in
    more than one checked scope is checked once, at the position of the
    first scope listed."""
    rx = line_regex(cfg)
    wanted = cfg.section('dates').get('line', DEFAULT_LINE).replace(
        '{date}', 'YYYY-MM-DD')
    exempt = [re.compile(pattern)
              for pattern in cfg.section('dates').get('exempt', [])]
    positions, findings = _scope_positions(cfg)
    today = datetime.date.today()
    seen = set()
    for scope_name, position in positions.items():
        for path in cfg.scope(scope_name):
            if path in seen:
                continue
            seen.add(path)
            findings += _check_one(root, path, position, rx, wanted,
                                   exempt, today)
    return findings


def _check_one(root, path, position, rx, wanted, exempt, today):
    """Findings for one page. `wanted` is the configured line with
    `YYYY-MM-DD` in place of the date, quoted in the missing-line message."""
    rel = path.relative_to(root).as_posix()
    if any(pattern.search(rel) for pattern in exempt):
        return []
    lines = read_text(path).splitlines()
    line = _top_line(lines) if position == 'top' else _bottom_line(lines)
    if line is False:
        return []
    match = rx.match(line) if line is not None else None
    if not match:
        if position == 'top':
            return [Finding(
                'MISSING LAST-MODIFIED', str(path),
                f"no `{wanted}` line right "
                f"after the title")]
        elsewhere = [number for number, text in enumerate(lines, 1)
                     if rx.match(text)]
        if elsewhere:
            return [Finding(
                'MISPLACED LAST-MODIFIED', str(path),
                f"the date line is on line {elsewhere[-1]}; in this scope it "
                f"is the last non-blank line of the file")]
        return [Finding(
            'MISSING LAST-MODIFIED', str(path),
            f"no `{wanted}` line as the last "
            f"non-blank line")]
    date = parse_date(match.group(1))
    if date is None:
        return [Finding(
            'INVALID DATE', str(path),
            f"Last modified says {match.group(1)}, which is not a real date")]
    if date > today:
        return [Finding(
            'FUTURE DATE', str(path),
            f"Last modified says {date}, which is after today ({today})")]
    return []

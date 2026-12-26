"""lessons-index: a numbered lessons-learned index has an entry and an
article for every number.

The check reads an index page with one entry per lesson,

    - **§N** [title](<dir>/N-slug.md) — the rule. Home: ... Enforced: ...

where each entry links its own article in a directory of `<N>-<slug>.md`
files and has the fields that say where the rule lives and what enforces
it. Other pages cite the numbers, so a gap is a finding: every number from
1 to the highest one used needs both an entry and an article. This check
tests only that each field is present. The checks that read links, skill
names and recipe names test what the field says.

The check reports nothing until `[lessons] page` is set, because not every
repo keeps such an index.

With `articles = "optional"`, a short lesson needs no article. Its entry
then has a title without a link:

    - **§N** Title — the rule. Home: ... Enforced: ...

With `check-home = true`, the check also reads what each Home names, as it
does for the table shape described below. The bundled `lesson-refs` check
tests the numbers that other files cite.

A repo may instead keep its lessons as one table (`shape = "table"`), one
row per lesson:

    | Lesson | Rule | Home |
    |---|---|---|
    | ... | test a checker against a case it should catch | AGENTS.md; skill `ship` |

Every row must have a non-empty Home, and every skill (`skill `x``) and
repo path (`` `src/x.py` ``) the Home names must resolve, by the same
lookups as `skills` and `paths`. Those are hard findings, because the Home
is where a reader looks for the rule. The check also reports a REVIEW when
the Home's files share none of the rule's distinctive terms (words of six
or more letters, compared on their first six letters, minus a stopword
list), because the rule may never have been added there. A rule with fewer
than two distinctive terms is not judged. The `symbol-refs` check covers a
name given beside a path in a Home.

Config (`[lessons]`):

    [lessons]
    page = "docs/lessons-learned.md"           # required to enable
    dir = "docs/lessons-learned"               # default: page minus .md
    exempt = ["NOTES.md"]                      # files in dir that aren't
                                               # lessons; default: none
    fields = ["Home", "Enforced"]              # each entry must carry `<f>: `
    marker = "§"                               # the number's prefix
    articles = "required"                      # or "optional" (index shape)
    check-home = false                         # index shape: read each Home
    shape = "index"                            # or "table" (see above)
    columns = ["Lesson", "Rule", "Home"]       # table shape: the header cells
    rule-column = "Rule"                       # table shape: which columns
    home-column = "Home"                       #   hold the rule and its Home
    min-overlap = 1                            # table shape: REVIEW below this
                                               #   many shared terms
"""
import posixpath
import re

from ..config import without_symlinks
from ..findings import Finding
from ..gitfiles import NotAGitCheckout, tracked_files
from ..mdcore import fences
from ..registry import check
from ..checks.paths import (DEFAULT_EXTS, all_suffixes, mention_rx,
                            normalize, resolves)
from ..checks.skills import SKILL_MENTION, skill_dirs
from ..textfile import read_text, split_lines

ARTICLE = re.compile(r'^(\d+)-[a-z0-9-]+\.md$')
# The entry separator: an em dash, or `--` where the page avoids one.
SEPARATOR = r'(?:—|--)'


def entry_rx(marker, optional=False):
    """An index entry: group 1 is its number, group 2 its link. With
    `optional`, a title without a link matches too, and group 2 is None."""
    title = r'\[[^\]]+\]\(([^)\s]+)\)'
    if optional:
        title = rf'(?:{title}|[^\[\s].*?)'
    return re.compile(
        r'^- \*\*' + re.escape(marker) + r'(\d+)\*\* ' + title + ' '
        + SEPARATOR + r' (.+)$')


def index_entries(text, marker):
    """[(line number, lesson number, line)] for each line of an index page
    that starts like an entry."""
    start = re.compile(r'^- \*\*' + re.escape(marker) + r'(\d+)\*\* ')
    return [(line_number, int(match.group(1)), line)
            for line_number, line in enumerate(split_lines(text), 1)
            if (match := start.match(line))]


def field_of(line, field, fields):
    """What an entry says after `<field>: `, up to the next of `fields`, or
    None when it lacks the field."""
    following = '|'.join(re.escape(other) for other in fields)
    match = re.search(rf'(?<![\w-]){re.escape(field)}: (.*?)'
                      rf'(?=(?<![\w-])(?:{following}): |$)', line)
    return match.group(1).strip().rstrip('.').strip() if match else None


@check('lessons-index', order=150,
       reads={'lessons': ('page', 'dir', 'exempt', 'fields', 'marker',
                          'shape', 'columns', 'rule-column',
                          'home-column', 'min-overlap', 'articles',
                          'check-home')})
def check_lessons_index(root, cfg):
    settings = cfg.section('lessons')
    page_rel = settings.get('page')
    if not page_rel:
        return []
    dir_rel = settings.get('dir', page_rel[:-3] if page_rel.endswith('.md')
                    else page_rel).rstrip('/')
    marker = settings.get('marker', '§')
    page = root / page_rel
    shape = settings.get('shape', 'index')
    if shape not in ('index', 'table'):
        return [Finding('LESSONS SHAPE', page_rel,
                        f'[lessons] shape is "{shape}", not "index" or '
                        '"table"')]
    if not page.is_file():
        return [Finding('MISSING LESSONS PAGE', page_rel,
                        '[lessons] page names no file')]
    if shape == 'table':
        return table_findings(root, cfg, page_rel)

    wanted = settings.get('articles', 'required')
    if wanted not in ('required', 'optional'):
        return [Finding('LESSONS SHAPE', page_rel,
                        f'[lessons] articles is "{wanted}", not "required" '
                        'or "optional"')]
    fields = settings.get('fields', ['Home', 'Enforced'])
    entries, unlinked, findings = _read_entries(
        read_text(page), page_rel, dir_rel, marker, fields,
        wanted == 'optional')
    if settings.get('check-home'):
        findings += _index_homes(root, cfg, page_rel, marker, fields)
    articles, article_findings = _read_articles(
        root, page, root / dir_rel, marker, set(settings.get('exempt', ())))
    findings += article_findings
    for number in range(1, max(entries | articles, default=0) + 1):
        if number not in entries:
            findings.append(Finding(
                'MISSING LESSON', page_rel, f"no entry for {marker}{number}"))
        if number in unlinked:
            if number in articles:
                findings.append(Finding(
                    'LESSON LINK', page_rel,
                    f"{marker}{number} has an article that its entry does "
                    'not link'))
        elif number not in articles and (
                number in entries or wanted == 'required'):
            findings.append(Finding(
                'MISSING ARTICLE', dir_rel,
                f"no {number}-*.md for {marker}{number}"))
    return findings


def _index_homes(root, cfg, page_rel, marker, fields):
    """Findings about what the Home of each index entry names."""
    settings = cfg.section('lessons')
    home_field = settings.get('home-column', 'Home')
    skills, _ = skill_dirs(root, cfg)
    tracked, findings = _tracked(root, page_rel)
    suffixes = all_suffixes(tracked) if tracked is not None else set()
    separator = re.compile(f' {SEPARATOR} ')
    first_field = re.compile(
        '|'.join(rf'(?<![\w-]){re.escape(field)}: ' for field in fields)
        or '$')
    for line_number, number, line in index_entries(
            read_text(root / page_rel), marker):
        where = f'{page_rel}:{line_number}'
        home = field_of(line, home_field, fields)
        if home is None:
            continue    # `fields` decides whether an entry needs one
        rule = first_field.split(separator.split(line, maxsplit=1)[-1])[0]
        findings += _home_findings(
            root, home, rule, f'{marker}{number}', where, home_field, skills,
            tracked, suffixes, settings.get('min-overlap', 1))
    return findings


def _read_entries(text, page_rel, dir_rel, marker, fields, optional):
    """({number of each entry on the index page}, {numbers whose entry has
    no link}, findings about the entries' form, links and fields)."""
    # Links on the page are relative to it, so an entry's link starts with
    # the article directory as seen from the page (`../wiki/arts/` from
    # `docs/`); a leading `./` on the link is ignored.
    page_parent = page_rel.rpartition('/')[0]
    prefix = posixpath.relpath(dir_rel, page_parent or '.') + '/'
    prefix = '' if prefix == './' else prefix
    start = f'- **{marker}'
    rx = entry_rx(marker, optional)

    findings = []
    numbers, unlinked = set(), set()
    for line_number, line in enumerate(split_lines(text), 1):
        if not line.startswith(start):
            continue
        where = f'{page_rel}:{line_number}'
        match = rx.match(line)
        if not match:
            findings.append(Finding('MALFORMED LESSON', where, line[:70]))
            continue
        number, link = int(match.group(1)), match.group(2)
        if number in numbers:
            findings.append(Finding(
                'DUPLICATE LESSON', where,
                f"{marker}{number} has two entries"))
        numbers.add(number)
        link = link and link.removeprefix('./')
        if link is None:
            unlinked.add(number)
        elif not link.startswith(f'{prefix}{number}-'):
            findings.append(Finding(
                'LESSON LINK', where,
                f"{marker}{number} links {link}, not its own article"))
        for field in fields:
            if not re.search(rf'(?<![\w-]){re.escape(field)}: ', line):
                findings.append(Finding(
                    'LESSON FIELD', where,
                    f"{marker}{number} has no `{field}:`"))
    return numbers, unlinked, findings


def _read_articles(root, page, art_dir, marker, exempt):
    """({number of each article in `art_dir`}, findings about the
    articles' names and titles)."""
    findings = []
    articles = {}
    for article in (without_symlinks(art_dir.glob('*.md'), art_dir)
                    if art_dir.is_dir() else []):
        rel = article.relative_to(root).as_posix()
        if article.name in exempt or article == page:
            continue
        match = ARTICLE.match(article.name)
        if not match:
            findings.append(Finding(
                'LESSON ARTICLE NAME', rel, "not `<N>-<slug>.md`"))
            continue
        number = int(match.group(1))
        if number in articles:
            findings.append(Finding(
                'DUPLICATE ARTICLE', rel,
                f"{marker}{number} already has {articles[number].name}"))
        articles[number] = article
        if not read_text(article).startswith(f'# {number}. '):
            findings.append(Finding(
                'LESSON ARTICLE TITLE', rel, f"title isn't `# {number}. ...`"))
    return set(articles), findings


# --- table shape ---------------------------------------------------------

STOPWORDS = frozenset("""
    about after against always another because before between cannot could
    during either every except further having itself maybe never other
    rather should simply since still their there these thing things those
    through under until using where whether which while without would
    """.split())
TERM = re.compile(r'[A-Za-z]{6,}')
STEM = 6
SEP_ROW = re.compile(r'^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$')
# A backticked path in a Home.
HOME_PATH = mention_rx(DEFAULT_EXTS)
TABLE_SEE = ("a lessons-table Home that holds no trace of the rule: add the "
             "rule to the Home, or point the row at where it lives")


def split_row(line):
    """The cells of a GFM table row: split on pipes not escaped with a
    backslash, outer pipes dropped, `\\|` read as a literal pipe."""
    body = line.strip()
    body = body[1:] if body.startswith('|') else body
    if body.endswith('|') and not body.endswith('\\|'):
        body = body[:-1]
    return [cell.strip().replace('\\|', '|')
            for cell in re.split(r'(?<!\\)\|', body)]


def terms(text):
    """A text's distinctive terms: words of six or more letters, lowered,
    stopwords out, cut to their first six letters so an inflection
    (`redact`, `redaction`) still matches."""
    return {word.lower()[:STEM] for word in TERM.findall(text)
            if word.lower() not in STOPWORDS}


def find_table(text, columns):
    """[(lineno, cells)] for the data rows of the first table outside a
    fence whose header cells equal `columns`; None when there is none."""
    lines = [(lineno, line) for lineno, line, kind in fences.scan_lines(text)
             if kind == fences.TEXT]
    for index, (_, line) in enumerate(lines):
        if '|' not in line or split_row(line) != columns:
            continue
        if index + 1 >= len(lines) or not SEP_ROW.match(lines[index + 1][1]):
            continue
        rows = []
        for row_number, row in lines[index + 2:]:
            if '|' not in row:
                break
            rows.append((row_number, split_row(row)))
        return rows
    return None


def table_findings(root, cfg, page_rel):
    settings = cfg.section('lessons')
    columns = settings.get('columns', ['Lesson', 'Rule', 'Home'])
    rule_col = settings.get('rule-column', 'Rule')
    home_col = settings.get('home-column', 'Home')
    if rule_col not in columns or home_col not in columns:
        return [Finding('LESSONS SHAPE', page_rel,
                        f'[lessons] columns lacks "{rule_col}" or '
                        f'"{home_col}"')]
    rows = find_table(read_text(root / page_rel), columns)
    if rows is None:
        return [Finding('LESSON TABLE', page_rel,
                        f'no table with the header | {" | ".join(columns)} |')]
    skills, _ = skill_dirs(root, cfg)
    tracked, findings = _tracked(root, page_rel)
    suffixes = all_suffixes(tracked) if tracked is not None else set()

    for lineno, cells in rows:
        where = f'{page_rel}:{lineno}'
        if len(cells) != len(columns):
            findings.append(Finding(
                'MALFORMED LESSON', where,
                f'{len(cells)} cells, header has {len(columns)}'))
            continue
        findings += _home_findings(
            root, cells[columns.index(home_col)],
            cells[columns.index(rule_col)], f'"{cells[0][:50]}"', where,
            home_col, skills, tracked, suffixes,
            settings.get('min-overlap', 1))
    return findings


def _tracked(root, page_rel):
    """({every tracked path}, []), or (None, [a REVIEW]) without git."""
    try:
        return set(tracked_files(root)), []
    except NotAGitCheckout:
        return None, [Finding(
            'LESSONS NEEDS GIT', page_rel,
            "not a git checkout: Home paths are not resolved", review=True)]


def _home_findings(root, home, rule, lesson, where, home_name, skills,
                   tracked, suffixes, min_overlap):
    """Findings about one lesson's Home: it is empty, it names a skill or a
    file that does not exist, or what it names lacks the rule's words."""
    if not home:
        return [Finding('EMPTY HOME', where, f'no {home_name} for {lesson}')]
    bodies, findings = _skill_homes(home, where, skills)
    if tracked is not None:
        path_bodies, path_findings = _path_homes(
            root, home, where, tracked, suffixes)
        bodies += path_bodies
        findings += path_findings
    return findings + _thin_home(rule, bodies, where, home_name, min_overlap)


def _skill_homes(home, where, skills):
    """(the text of every file of the skills a Home names, a finding for
    each skill that does not exist). `skills` is {name: directory}."""
    bodies, findings = [], []
    for mention in SKILL_MENTION.finditer(home):
        name = mention.group(1) or mention.group(2)
        if name not in skills:
            findings.append(Finding(
                'UNKNOWN HOME', where, f'skill `{name}` has no directory'))
            continue
        bodies += [skill_file.read_text(errors='replace')
                   for skill_file in without_symlinks(
                       skills[name].rglob('*.md'), skills[name])]
    return bodies, findings


def _path_homes(root, home, where, tracked, suffixes):
    """(the text of every tracked file the paths in a Home match, a
    finding for each path that matches none). A file that can't be read as
    text is left out."""
    bodies, findings = [], []
    for mention in HOME_PATH.finditer(home):
        token = mention.group(1)
        if not resolves(token, tracked, suffixes):
            findings.append(Finding(
                'UNKNOWN HOME', where, f'`{token}` names no tracked file'))
            continue
        name = normalize(token)
        for path in tracked:
            if path == name or path.endswith('/' + name):
                try:
                    bodies.append(read_text(root / path))
                except (OSError, UnicodeDecodeError):
                    pass
    return bodies, findings


def _thin_home(rule, bodies, where, home_col, min_overlap):
    """[a REVIEW] when `bodies`, the text of a rule's Home, share fewer
    than `min_overlap` of the rule's distinctive terms, else []."""
    rule_terms = terms(rule)
    if not bodies or len(rule_terms) < 2:
        return []
    shared = rule_terms & terms('\n'.join(bodies))
    if len(shared) >= min_overlap:
        return []
    return [Finding(
        'THIN HOME', where,
        f"the {home_col} shares {len(shared)} of the rule's "
        f"{len(rule_terms)} distinctive terms",
        review=True, see=TABLE_SEE)]

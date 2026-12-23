"""siblings: a long page has a condensed sibling, and an edit to the page
is followed by one to the sibling.

A long page written for a human reader can have a condensed sibling,
`<page>-for-agents.md`, for an agent that loads it mid-task. The two
state the same facts by design, so this check compares their dates to
catch an edit made to one and not the other.

- **stale**: both pages carry a last-modified line (its shape is checked
  by `dates`). A sibling dated earlier than its source means the source
  was edited and the sibling was not, so the sibling may now state a
  fact that is no longer true. Equal dates pass, because that is the
  edit made in the same change that the convention asks for.
- An older sibling also passes when it carries a reviewed line dated on
  or after the source's date. That line records an edit to the source
  that needed nothing in the sibling, without changing the sibling's own
  date and without failing the run. The line needs a reason, and its
  date cannot be in the future, because a future date would keep the
  pair from ever being reported.
- **missing**: a page over the word line with no sibling and no folded
  first section.
- **budget** is REVIEW only. A sibling should be short, but a page that is
  mostly commands cannot be shortened below a certain length, and dropping
  a fact to meet a word count is worse than going over it."""
import datetime
import re

from ..findings import Finding
from ..registry import check
from ..textfile import read_text, split_lines

SYNC_SEE = ("the source was edited without its condensed sibling following; "
            "follow the edit or land a dated reviewed-line -- don't bump "
            "the sibling's date to clear it")

# The advice for a page with no sibling, a sibling with no source, or a
# pair that don't link each other. SYNC_SEE is the advice for a pair whose
# dates disagree.
PAIR_SEE = ("a long page needs a condensed `<page>-for-agents.md` sibling or "
            "a first section such as `## Quick facts`; each page of a pair "
            "links the other, and a sibling without its source is renamed "
            "or deleted")

# The reviewed line, written on the sibling under its last-modified line:
#     _Sibling reviewed: 2026-09-11 -- header reorder, no facts moved_
# It means someone read the source as of that date and confirmed nothing
# here needs to change. A reason is required, because a bare "reviewed"
# would let someone pass the check without saying what they checked.
REVIEWED_LINE = re.compile(
    r'^_Sibling reviewed: (\d{4}-\d{2}-\d{2})\s*(?:--|—)\s*(\S.*?)_\s*$')

# Exempt from requiring a sibling (an exempt page may still have one).
# Empty by default: which pages are exempt is a repo convention, so it
# belongs in that repo's config.
DEFAULT_EXEMPT = ()


def _settings(cfg):
    section = cfg.section('siblings')
    return {
        'suffix': section.get('suffix', '-for-agents'),
        'required_words': int(section.get('required-words', 1000)),
        'budget': float(section.get('budget', 0.5)),
        'fold': section.get('fold-heading', 'Quick facts'),
        'exempt': [re.compile(rx)
                   for rx in section.get('exempt', DEFAULT_EXEMPT)],
    }


def sibling_pairs(pages, suffix):
    """(source, sibling) for every `<page><suffix>.md` in `pages`. The pair
    is returned even when the source does not exist; the caller reports
    that as ORPHAN SIBLING."""
    pairs = []
    for sib in pages:
        if sib.name.endswith(f'{suffix}.md'):
            source = sib.with_name(
                sib.name[:-len(f'{suffix}.md')] + '.md')
            pairs.append((source, sib))
    return pairs


def _words(text):
    """The word count `wc -w` gives, so a reader can check a budget finding
    with that command."""
    return len(text.split())


def _reviewed(text):
    """The sibling's reviewed date and reason, or (None, None). Reads the
    first 8 lines, two more than `last_modified` reads, because the
    reviewed line sits under the last-modified line. A line whose date
    isn't a real day gives (False, raw-date): the line is present, but
    has no usable date."""
    from .dates import parse_date
    for line in split_lines(text)[:8]:
        match = REVIEWED_LINE.match(line)
        if match:
            date = parse_date(match.group(1))
            if date is None:
                return False, match.group(1)
            return date, match.group(2).strip()
    return None, None


def _review_date(sib_text, rel_sib):
    """(date, reason, findings): the sibling's reviewed line, with None for
    a date that can't excuse an older sibling, and a finding saying why it
    can't."""
    date, reason = _reviewed(sib_text)
    if date is False:
        return None, None, [Finding(
            'INVALID REVIEW DATE', rel_sib,
            f"Sibling reviewed says {reason}, which is not a real "
            f"date -- it can't excuse a stale pair", see=SYNC_SEE)]
    if date and date > datetime.date.today():
        return None, reason, [Finding(
            'FUTURE REVIEW', rel_sib,
            f"Sibling reviewed says {date}, which is after today "
            f"({datetime.date.today()}) -- a future date would satisfy "
            f"this pair's staleness guard forever", see=SYNC_SEE)]
    return date, reason, []


def _check_dates(src_text, sib_text, rel_src, rel_sib, date_rx):
    """Findings for a sibling dated earlier than its source, and for a
    reviewed line that can't be used."""
    from .dates import last_modified
    src_date = last_modified(src_text, date_rx)
    sib_date = last_modified(sib_text, date_rx)
    rev_date, rev_reason, findings = _review_date(sib_text, rel_sib)
    if not (src_date and sib_date and sib_date < src_date):
        return findings
    if not rev_date:
        findings.append(Finding(
            'STALE SIBLING', rel_sib,
            f"Last modified {sib_date} is older than {rel_src}'s "
            f"{src_date} -- that page was edited without its "
            f"condensed sibling following in the same change. If "
            f"the edit genuinely had nothing to sync, say so with "
            f"a `_Sibling reviewed: {src_date} -- <reason>_` line "
            f"here rather than bumping the date above", see=SYNC_SEE))
    elif rev_date < src_date:
        findings.append(Finding(
            'STALE SIBLING', rel_sib,
            f"Sibling reviewed {rev_date} ({rev_reason}) predates "
            f"{rel_src}'s {src_date} -- that page has been edited "
            f"again since the review; re-read it and either follow "
            f"the edit here or re-date the review", see=SYNC_SEE))
    return findings


def _check_budget(src_text, sib_text, rel_src, rel_sib, share):
    """[a REVIEW] when the sibling has more than `share` of its source's
    words, else []."""
    src_words, sib_words = _words(src_text), _words(sib_text)
    budget = int(src_words * share)
    if sib_words <= budget:
        return []
    return [Finding(
        'REVIEW', rel_sib,
        f"{sib_words} words against a {budget}-word budget "
        f"({int(share * 100)}% of {rel_src}'s {src_words}) "
        f"-- cut narration, not facts; if what's left is all "
        f"load-bearing, over is the right answer", review=True)]


def _check_pair(root, source, sib, options, date_rx):
    """Every finding for one page and its sibling, both of which exist."""
    rel_src = source.relative_to(root).as_posix()
    rel_sib = sib.relative_to(root).as_posix()
    src_text, sib_text = read_text(source), read_text(sib)
    findings = _check_dates(src_text, sib_text, rel_src, rel_sib, date_rx)
    findings += _check_budget(src_text, sib_text, rel_src, rel_sib,
                              options['budget'])
    if sib.name not in src_text:
        findings.append(Finding(
            'NO SIBLING LINK', rel_src,
            f"doesn't link to {sib.name}", see=PAIR_SEE))
    if source.name not in sib_text:
        findings.append(Finding(
            'NO SOURCE LINK', rel_sib,
            f"doesn't link back to {source.name}", see=PAIR_SEE))
    return findings


def _check_unpaired(path, rel, options):
    """[a finding] when a page with no sibling is long enough to need one
    and does not open with its own summary section, else []."""
    from ..mdcore.headings import first_section
    text = read_text(path)
    words = _words(text)
    if (words < options['required_words']
            or first_section(text) == options['fold']):
        return []
    return [Finding(
        'MISSING SIBLING', rel,
        f"{words} words, over the {options['required_words']}-word line, "
        f"but has neither a {path.stem}{options['suffix']}.md nor `## "
        f"{options['fold']}` as its first section", see=PAIR_SEE)]


@check('siblings', order=140,
       reads={'siblings': ('suffix', 'required-words', 'budget',
                           'fold-heading', 'exempt'),
              'dates': ('line',)})
def check_siblings(root, cfg):
    from .dates import line_regex
    options = _settings(cfg)
    date_rx = line_regex(cfg)
    pages = cfg.scope('pages')
    findings = []
    have_sibling = set()
    for source, sib in sibling_pairs(pages, options['suffix']):
        if source.exists():
            have_sibling.add(source)
            findings += _check_pair(root, source, sib, options, date_rx)
        else:
            findings.append(Finding(
                'ORPHAN SIBLING', sib.relative_to(root).as_posix(),
                f"no {source.relative_to(root).as_posix()} for it to "
                f"condense", see=PAIR_SEE))

    for path in pages:
        rel = path.relative_to(root).as_posix()
        if (path in have_sibling
                or path.name.endswith(f"{options['suffix']}.md")
                or any(rx.search(rel) for rx in options['exempt'])):
            continue
        findings += _check_unpaired(path, rel, options)
    return findings

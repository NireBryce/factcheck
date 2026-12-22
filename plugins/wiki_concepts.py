"""concepts: checks the recent-concepts page and the glossary, without
calling a model.

wiki/concepts/recent.md lists newly introduced concepts, newest first,
and is capped at the wiki's long-page word count ([siblings]
required-words). glossary.md takes what overflows, alphabetically. The
format, the cap and the rotation live in wiki/meta/scripts/concepts.py,
which this file imports, so the check and that script read an entry the
same way.

Hard findings (a run fails):
- recent.md over the cap: run `wiki/meta/scripts/concepts.py rotate`.
- an entry missing its date line, definition, `Where:` or `Anchor:`.
- a `Where:` path that doesn't exist, or an anchor found in none of the
  `Where` files. The concept was likely renamed, moved or removed; fix or
  delete the entry.
- recent.md out of newest-first order, the glossary out of alphabetical
  order, or one term on both pages.

REVIEW (never fails): entries whose Checked date is REVIEW_DAYS old or
more, and a `_Last swept for new concepts:_` date as old. They mean it is
time to run the two Haiku passes in skill `wiki-concepts`. This check never
calls a model, so CI gives the same result each time and costs nothing. A
missing or future sweep date is a hard finding.
"""
import datetime
import sys

from factcheck.findings import Finding
from factcheck.registry import check

SEE = 'skill `wiki-concepts`'


def _load(root):
    sys.path.insert(0, str(root / 'wiki' / 'meta' / 'scripts'))
    # The parser this check shares with the script; see the module
    # docstring.
    import concepts
    return concepts


@check('concepts', order=160)
def check_concepts(root, cfg):
    concepts = _load(root)
    today = datetime.date.today()
    findings = []

    def hard(page, message):
        findings.append(Finding('CONCEPTS', page, message, see=SEE))

    pages = {}
    for page in (concepts.RECENT, concepts.GLOSSARY):
        path = root / page
        if not path.exists():
            hard(page, 'missing')
            continue
        text = path.read_text()
        if f'\n{concepts.ENTRIES_HEADING}\n' not in text:
            hard(page, f'no `{concepts.ENTRIES_HEADING}` heading')
        pages[page] = (text, concepts.split_page(text)[1])

    if concepts.RECENT in pages:
        text, entries = pages[concepts.RECENT]
        limit = int(cfg.section('siblings').get('required-words',
                                                concepts.DEFAULT_WORD_LIMIT))
        count = concepts.words(text)
        if count > limit:
            hard(concepts.RECENT,
                 f'{count} words, over the {limit}-word cap: run `wiki/meta/'
                 'scripts/concepts.py rotate` to move the oldest entries to the '
                 'glossary')
        dates = [entry.introduced or '' for entry in entries]
        if dates != sorted(dates, reverse=True):
            hard(concepts.RECENT,
                 'entries are not newest first by Introduced date')
        swept = concepts.swept_date(text)
        if swept is None:
            hard(concepts.RECENT,
                 'no `_Last swept for new concepts: YYYY-MM-DD_` line')
        else:
            try:
                swept_on = datetime.date.fromisoformat(swept)
            except ValueError:
                swept_on = None
                hard(concepts.RECENT, f'sweep date {swept} is not a real date')
            if swept_on and swept_on > today:
                hard(concepts.RECENT, f'sweep date {swept} is in the future')
            elif swept_on and (today - swept_on).days >= concepts.REVIEW_DAYS:
                findings.append(Finding(
                    'CONCEPTS', concepts.RECENT,
                    f'last swept for new concepts on {swept}, '
                    f'{concepts.REVIEW_DAYS}+ days ago: run the new-concepts '
                    'sweep in skill `wiki-concepts`',
                    review=True))

    if concepts.GLOSSARY in pages:
        terms = [entry.term.casefold()
                 for entry in pages[concepts.GLOSSARY][1]]
        if terms != sorted(terms):
            hard(concepts.GLOSSARY, 'entries are not alphabetical by term')

    seen = {}
    due = []
    for page, (_, entries) in pages.items():
        for entry in entries:
            label = f'`{entry.term}`'
            key = entry.term.casefold()
            if key in seen:
                hard(page, f'{label} is also an entry on {seen[key]}')
            seen[key] = page
            problems = entry.problems(today)
            for problem in problems:
                hard(page, f'{label}: {problem}')
            if problems:
                continue
            for missing in concepts.missing_paths(root, entry):
                hard(page, f'{label}: Where path `{missing}` does not exist')
            if not concepts.anchor_found(root, entry):
                hard(page, f'{label}: anchor `{entry.anchor}` is in none of '
                     'its Where files; the concept moved, was renamed or '
                     'is gone')
            if concepts.due(entry, today, concepts.REVIEW_DAYS):
                due.append(entry.term)

    if due:
        findings.append(Finding(
            'CONCEPTS', concepts.RECENT,
            f'{len(due)} concept entries last checked '
            f'{concepts.REVIEW_DAYS}+ days ago ({", ".join(due)}): run the '
            'Haiku relevance pass in skill `wiki-concepts`',
            review=True))
    return findings

"""review-age: dated review lines that have gone too long without a review.

Some doc entries need a periodic read no static check can do: does this
definition still describe the code? A repo records when that read last
happened with a dated line. This check reports the entries whose date is
older than a set number of days, as REVIEW (never failing a run), and
names what to run. Opt-in: nothing runs until `pattern` is set.

    [review-age]
    pattern = '^_Checked: (?P<date>\\d{4}-\\d{2}-\\d{2})_$'
    days = 30
    files = ["docs/concepts/*.md"]
    label = "heading"
    action = "run the relevance pass in skill `concepts`"

- `pattern` is a regex matched against each line outside fenced code; its
  named group `date` holds a YYYY-MM-DD date. Required.
- `days` (default 30): an entry this many days old or more is due.
- `files`: globs narrowing scope `pages`; default every page in it.
- `label`: `"heading"` (default) names an entry by the nearest heading
  above its date line; `"line"` by its line number.
- `action`: text appended to the finding, saying what to run.

Several kinds of dated line can be watched at once with an array of
tables, `[[review-age]]`, each taking the same keys.

Findings:
- REVIEW, one per page: the due entries, their dates and the action.
- **REVIEW-AGE CONFIG** (hard): a pattern that doesn't compile or has no
  `date` group, or a `label` other than the two above.
- **BAD REVIEW DATE** (hard): a matched date that isn't a real date or is
  in the future. A future date would silence the entry indefinitely, the
  same reason `dates` rejects one.
"""
import datetime
import re

from ..findings import Finding
from ..globs import glob_regex
from ..mdcore import fences
from ..registry import check

DEFAULT_DAYS = 30
HEADING = re.compile(r'^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$')
SEE = ("do the review the action names, then update each entry's date; "
       "don't bump a date without reviewing")


def today():
    """The date entries are aged against; a function so tests can pin it."""
    return datetime.date.today()


def watches(cfg):
    """The configured watches: the section as one table or an array of
    tables, keeping only those that set `pattern`."""
    section = cfg.section('review-age')
    tables = section if isinstance(section, list) else [section]
    return [table for table in tables
            if isinstance(table, dict) and table.get('pattern')]


def entries(text, regex):
    """(line number, date string, nearest heading or None) per match,
    outside fenced code."""
    heading = None
    for lineno, line, kind in fences.scan_lines(text):
        if kind != fences.TEXT:
            continue
        match = HEADING.match(line)
        if match:
            heading = match.group(1)
            continue
        match = regex.search(line)
        if match:
            yield lineno, match.group('date'), heading


@check('review-age', order=155)
def check_review_age(root, cfg):
    findings = []
    now = today()
    pages = [(path.relative_to(root).as_posix(), path)
             for path in cfg.scope('pages')]
    for index, watch in enumerate(watches(cfg)):
        where = f'[review-age] #{index + 1}'
        try:
            regex = re.compile(watch['pattern'])
        except re.error as error:
            findings.append(Finding('REVIEW-AGE CONFIG', where,
                                    f'pattern does not compile: {error}'))
            continue
        if 'date' not in regex.groupindex:
            findings.append(Finding('REVIEW-AGE CONFIG', where,
                                    'pattern has no named group `date`'))
            continue
        label = watch.get('label', 'heading')
        if label not in ('heading', 'line'):
            findings.append(Finding(
                'REVIEW-AGE CONFIG', where,
                f'label {label!r} is not "heading" or "line"'))
            continue
        days = int(watch.get('days', DEFAULT_DAYS))
        action = watch.get('action', '')
        globs = [glob_regex(pattern) for pattern in watch.get('files', [])]
        for rel, path in pages:
            if globs and not any(rx.match(rel) for rx in globs):
                continue
            due = []
            for lineno, stamp, heading in entries(path.read_text(), regex):
                try:
                    dated = datetime.date.fromisoformat(stamp)
                except ValueError:
                    findings.append(Finding(
                        'BAD REVIEW DATE', f'{rel}:{lineno}',
                        f'{stamp} is not a real date'))
                    continue
                if dated > now:
                    findings.append(Finding(
                        'BAD REVIEW DATE', f'{rel}:{lineno}',
                        f'{stamp} is in the future'))
                    continue
                if (now - dated).days >= days:
                    name = (heading if label == 'heading' and heading
                            else f'line {lineno}')
                    due.append(f'{name} ({stamp})')
            if due:
                message = (f'{len(due)} reviewed {days}+ days ago: '
                           + ', '.join(due))
                if action:
                    message += f' -- {action}'
                findings.append(Finding('REVIEW-AGE', rel, message,
                                        review=True, see=SEE))
    return findings

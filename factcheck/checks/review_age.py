"""review-age: reports docs whose dated review line is older than a set
number of days.

A program cannot tell whether a definition still describes the code, so
someone has to reread it from time to time, and a dated line records when
they last did. This check reports the entries whose date is too old, as
REVIEW, and names what to run. It does nothing until `pattern` is set.

    [review-age]
    pattern = '^_Checked: (?P<date>\\d{4}-\\d{2}-\\d{2})_$'
    days = 30
    files = ["docs/concepts/*.md"]
    label = "heading"
    action = "run the relevance pass in skill `concepts`"

- `pattern` is a regex matched against each line outside fenced code; its
  named group `date` holds a YYYY-MM-DD date. Required. A match where the
  group took no part (an optional group) is skipped.
- `days` (default 30): a whole number of days, 0 or more; an entry this
  many days old or more is due.
- `files`: a list of globs narrowing scope `pages`; default every page in
  it.
- `label`: `"heading"` (default) names an entry by the nearest ATX (`#`)
  heading above its date line, or by line number when none is above it;
  `"line"` always by line number. Setext (underlined) headings aren't
  read.
- `action`: text appended to the finding, saying what to run.

Several kinds of dated line can be watched at once with an array of
tables, `[[review-age]]`, each taking the same keys.

Findings:
- **REVIEW-AGE** (REVIEW, never fails a run), one per page: the due
  entries, their dates and the action.
- **REVIEW-AGE CONFIG** (hard): a pattern that isn't a string, doesn't
  compile or has no `date` group; a watch that sets other keys but no
  pattern, or isn't a table; a `days` that isn't a whole number 0 or
  more; `files` that isn't a list of strings; or a `label` other than the
  two above.
- **BAD REVIEW DATE** (hard): a matched date that isn't a real YYYY-MM-DD
  date or is in the future. An entry with a future date would not come due
  until long after its last review.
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
    """Today's date, which each entry's age is counted from. It is a
    function so that tests can replace it."""
    return datetime.date.today()


ISO_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')


def watches(cfg):
    """The configured watches: the section as one table or an array of
    tables. An absent or empty section gives none, so the check is off."""
    section = cfg.section('review-age')
    tables = section if isinstance(section, list) else [section]
    return [table for table in tables if table != {}]


def config_error(watch):
    """Why the settings of a watch can't be used, or None. The caller
    checks that the pattern compiles, because it needs the compiled
    regex."""
    if not isinstance(watch, dict):
        return f'{watch!r} is not a table'
    pattern = watch.get('pattern')
    if pattern is None:
        return 'sets keys but no `pattern`, so it watches nothing'
    if not isinstance(pattern, str) or not pattern:
        return f'pattern {pattern!r} is not a regex string'
    label = watch.get('label', 'heading')
    if label not in ('heading', 'line'):
        return f'label {label!r} is not "heading" or "line"'
    days = watch.get('days', DEFAULT_DAYS)
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        return f'days {days!r} is not a whole number 0 or more'
    files = watch.get('files', [])
    if not (isinstance(files, list)
            and all(isinstance(glob, str) for glob in files)):
        return f'files {files!r} is not a list of globs'
    return None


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
        if match and match.group('date') is not None:
            yield lineno, match.group('date'), heading


@check('review-age', order=155,
       reads={'review-age': ('pattern', 'label', 'days', 'files',
                             'action')})
def check_review_age(root, cfg):
    findings = []
    now = today()
    pages = [(path.relative_to(root).as_posix(), path)
             for path in cfg.scope('pages')]
    for index, watch in enumerate(watches(cfg)):
        where = f'[review-age] #{index + 1}'
        error = config_error(watch)
        if error:
            findings.append(Finding('REVIEW-AGE CONFIG', where, error))
            continue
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
        days = watch.get('days', DEFAULT_DAYS)
        action = watch.get('action', '')
        globs = [glob_regex(pattern) for pattern in watch.get('files', [])]
        for rel, path in pages:
            if globs and not any(rx.match(rel) for rx in globs):
                continue
            due = []
            text = path.read_text(errors='replace')
            for lineno, stamp, heading in entries(text, regex):
                try:
                    if not ISO_DATE.fullmatch(stamp):
                        raise ValueError(stamp)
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

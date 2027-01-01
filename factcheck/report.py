"""How a run's findings are laid out.

`lines` prints one line per finding, in the order the checks ran, so a
script can search the output. `grouped` is for a person: it puts the
findings of each file together, sorted by line, wraps long messages to the
terminal's width and ends with a count. `json` prints one JSON object per
finding, for a program to read. `choose` picks one from the `--format`
option.

All three take findings whose paths the CLI has already made relative to
the repository root, and return a list of lines.
"""
import json
import os
import re
import shutil
import textwrap

from .findings import advice_by_text, see_lines

FORMATS = ('auto', 'lines', 'grouped', 'json')
# A finding's path may end in `:12` or `:4-6`.
LOCATION = re.compile(r'^(?P<file>.+?):(?P<first>\d+)(?P<rest>-\d+)?$')
BOLD, RED, YELLOW, RESET = '\x1b[1m', '\x1b[1;31m', '\x1b[33m', '\x1b[0m'
MAX_WIDTH = 120
# Below this many columns for the message, it goes on a line of its own.
MIN_MESSAGE = 36


def choose(wanted, out):
    """The layout for the `--format` value `wanted`. `auto` means grouped
    when `out` is a terminal and lines everywhere else; any other name is
    itself, so `json` passes through."""
    if wanted == 'auto':
        return 'grouped' if out.isatty() else 'lines'
    return wanted


def use_color(out):
    """True when `out` is a terminal that shows color and the user has not
    turned color off with NO_COLOR (https://no-color.org: any value but an
    empty one)."""
    return (out.isatty() and not os.environ.get('NO_COLOR')
            and os.environ.get('TERM') != 'dumb')


def terminal_width():
    return min(shutil.get_terminal_size().columns, MAX_WIDTH)


def lines(findings):
    """One line per finding, then one per piece of advice."""
    return [*map(str, findings), *see_lines(findings)]


def json_lines(findings):
    """One JSON object per finding, for a program to read. An object has
    tag, path, message and review, and see when the finding carries
    advice. The CLI prints a run's status lines on stderr, so stdout
    holds nothing but these objects, and a run with no findings prints
    none."""
    objects = []
    for finding in findings:
        tag = None if finding.tag is None else str(finding.tag)
        entry = {'tag': tag, 'path': str(finding.path),
                 'message': finding.message, 'review': finding.review}
        if finding.see:
            entry['see'] = str(finding.see)
        objects.append(json.dumps(entry))
    return objects


def grouped(findings, width, color, finished=True, fail_review=False):
    """The findings by file, the advice, and a closing count. `finished` is
    False when a check could not run, so the run has not passed.
    `fail_review` is True under `--fail-on-review`, where REVIEW findings
    fail the run."""
    out = []
    by_file = {}
    for finding in findings:
        file, line = _location(finding.path)
        by_file.setdefault(file, []).append((line, finding))
    for file in sorted(by_file):
        out += [_paint(file, BOLD, color),
                *_file_lines(by_file[file], width, color), '']
    advice = advice_by_text(findings)
    if advice:
        out.append(_paint('How to fix', BOLD, color))
        for text, tags in advice.items():
            out += _wrap(f"{', '.join(tags)}: {text}", width, '  ', '    ')
        out.append('')
    return [*out, _count(findings, color, finished, fail_review)]


def _location(path):
    """(file, (first line, label)) for a finding's path. The line is 0 and
    the label empty when the path has none."""
    match = LOCATION.match(str(path))
    if not match:
        return str(path), (0, '')
    first, rest = match['first'], match['rest'] or ''
    word = 'lines' if rest else 'line'
    return match['file'], (int(first), f'{word} {first}{rest}')


def _file_lines(entries, width, color):
    """The lines for one file's `entries`, [((line, label), finding)]."""
    entries = sorted(entries, key=lambda entry: entry[0][0])
    number_width = max(len(label.partition(' ')[2])
                       for (_, label), _ in entries)
    rows = []
    for (_, label), finding in entries:
        word, _, number = label.partition(' ')
        rows.append((f'{word} {number:>{number_width}}' if label else '',
                     _shown_tag(finding), finding))
    label_width = max(len(label) for label, _, _ in rows)
    tag_width = max(len(tag) for _, tag, _ in rows)
    out = []
    for label, tag, finding in rows:
        start = f'  {label:<{label_width}}  ' if label_width else '  '
        painted = _paint(tag, YELLOW if finding.review else RED, color)
        column = len(start) + tag_width + 2
        if width - column >= MIN_MESSAGE:
            first, *rest = _wrap(finding.message, width - column) or ['']
            out.append(start + painted + ' ' * (tag_width - len(tag) + 2)
                       + first)
            out += [' ' * column + line for line in rest]
        else:
            out.append(start + painted)
            out += _wrap(finding.message, width, ' ' * 6, ' ' * 6)
    return out


def _shown_tag(finding):
    """A REVIEW finding's tag with REVIEW before it. Some checks use REVIEW
    as the tag itself, and a plugin may leave a REVIEW finding's tag out,
    because the `lines` layout does not print it."""
    if not finding.review:
        return str(finding.tag)
    if finding.tag in (None, '', 'REVIEW'):
        return 'REVIEW'
    return f'REVIEW {finding.tag}'


def _wrap(text, width, first='', rest=''):
    # A path or a link is never split, so it can still be copied. One that
    # is wider than the terminal runs over.
    return textwrap.wrap(text, max(width, 20), initial_indent=first,
                         subsequent_indent=rest, break_long_words=False,
                         break_on_hyphens=False)


def _paint(text, code, color):
    return f'{code}{text}{RESET}' if color else text


def _count(findings, color, finished, fail_review):
    hard = [finding for finding in findings if not finding.review]
    counted = hard or findings
    review = len(findings) - len(hard)
    files = len({_location(finding.path)[0] for finding in counted})
    number = f"{len(counted)} finding{'s' * (len(counted) != 1)}"
    where = f"in {files} file{'s' * (files != 1)}"
    if not hard:
        verdict = 'Failed: ' if fail_review else 'Passed: '
        return _paint(f"{verdict if finished else ''}{number} to review "
                      f"{where}", RED if fail_review else YELLOW, color)
    more = f', and {review} more to review' if review else ''
    return _paint(f'Failed: {number} {where}{more}', RED, color)

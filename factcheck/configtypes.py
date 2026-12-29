"""The kind of value that each built-in config setting takes.

A check reads its settings as they are, so a value of the wrong kind made it
stop with a traceback, or do nothing: `docs = "README.md"` in `[scopes]` was
read as a list of letters, which matched no file, and the run ended with "no
findings". `problems` finds such a value before a check reads it, and the
command line (cli.py) prints it and exits 2.

SETTINGS holds a Kind for each section and key that a built-in check, a
fixer or factcheck itself reads. tests/test_configtypes.py fails when one is
missing, so a new setting needs a line here. A section that is not in the
table belongs to a plugin of the repository and can hold anything, and so
can a key that no check reads, which the `config-keys` check reports.

A Kind accepts each value that its check can use, also one that the book does
not show, such as `max-lines = false` for no limit. Before you refuse a value
in the config here, run each form that the book documents and that a check
can use, on the version before your change.

CHECKED is for a setting whose check looks at the value and says what is
wrong with it.
"""
import re
from fnmatch import fnmatchcase
from typing import Callable, NamedTuple

from . import oldnames


class Kind(NamedTuple):
    """What a message calls the value, and whether a value is one."""
    name: str
    fits: Callable[[object], bool]


def _is_whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_text(value):
    return isinstance(value, str)


def _is_regex(value, groups=0):
    try:
        return _is_text(value) and re.compile(value).groups >= groups
    except re.error:
        return False


def _list_of(fits):
    return lambda value: isinstance(value, list) and all(map(fits, value))


def _table_of(fits):
    return lambda value: isinstance(value, dict) and all(
        map(fits, value.values()))


def _is_counter(value):
    return _is_whole(value) or (isinstance(value, dict)
                                and _is_text(value.get('glob')))


def _is_command_tree(value):
    if not isinstance(value, dict):
        return False
    if 'file' in value:
        return (_is_text(value['file'])
                and _is_regex(value.get('pattern'), groups=1))
    # The other keys are options of that plugin, and can hold anything.
    return _is_text(value.get('plugin'))


CHECKED = Kind('any value', lambda value: True)
FLAG = Kind('true or false', lambda value: isinstance(value, bool))
WHOLE = Kind('a whole number', _is_whole)
WHOLE_OR_OFF = Kind('a whole number, or false',
                    lambda value: value is False or _is_whole(value))
NUMBER = Kind('a number', lambda value: _is_whole(value)
              or isinstance(value, float))
TEXT = Kind('a string', _is_text)
TEXT_OR_OFF = Kind('a string, or false',
                   lambda value: value is False or _is_text(value))
TEXTS = Kind('a list of strings', _list_of(_is_text))
REGEX = Kind('a valid regular expression', _is_regex)
REGEXES = Kind('a list of valid regular expressions', _list_of(_is_regex))

SETTINGS = {
    'caps': {'*': CHECKED},
    'checks': {'disabled': TEXTS},
    'commands': {
        'prog': TEXT, 'table-headings': TEXTS,
        'tree': Kind('{ file = "...", pattern = "a regular expression with a '
                     'group" } or { plugin = "..." }', _is_command_tree)},
    'contents': {'exempt': REGEXES, 'min-headings': WHOLE},
    'counts': {
        'noun': TEXT, 'classes': TEXTS, 'source': TEXT, '*-counter': TEXT,
        'counters': Kind('a table of whole numbers or { glob = "..." }',
                         _table_of(_is_counter))},
    'dates': {
        'exempt': REGEXES,
        'line': Kind('a string that contains {date}',
                     lambda value: _is_text(value) and '{date}' in value),
        'scopes': Kind('a table of strings', _table_of(_is_text))},
    'docrefs': {
        'agent-module': TEXT_OR_OFF, 'count-nouns': TEXTS, 'exempt': REGEXES,
        'moved-dirs': Kind('a table of strings', _table_of(_is_text))},
    'drift': {'enable': FLAG, 'min-commits': WHOLE, 'min-dir-depth': WHOLE,
              'top': WHOLE},
    'fix-refs': {'exclude': TEXTS},
    'history': {'enable': FLAG},
    'issue-refs': {'all': FLAG, 'enable': FLAG, 'foreign': TEXTS,
                   'repo': TEXT},
    'lesson-refs': {'exclude': TEXTS, 'extensions': TEXT, 'home-cites': TEXT},
    'lessons': {
        'articles': TEXT, 'check-home': FLAG, 'columns': TEXTS,
        'dir': Kind('the name of a directory in the repository',
                    lambda value: _is_text(value) and value.strip('/') != ''),
        'exempt': TEXTS, 'fields': TEXTS, 'home-column': TEXT, 'marker': TEXT,
        'min-overlap': WHOLE, 'page': TEXT, 'rule-column': TEXT,
        'shape': TEXT},
    'mirrors': {'*': CHECKED},
    'no-faces': {
        'allow-marker': TEXT_OR_OFF, 'exempt': TEXTS,
        'ascii-faces': Kind('a regular expression with a group',
                            lambda value: _is_regex(value, groups=1)),
        'glyphs': Kind('a string or a list of strings', lambda value:
                       _is_text(value) or _list_of(_is_text)(value))},
    'paths': {'enable': FLAG, 'exts': TEXTS, 'ignore': REGEXES},
    'pins': {'*': CHECKED},
    'plugins': {'*': CHECKED},
    'portals': {'dir': CHECKED},
    'recipes': {'justfile': TEXT},
    'restatement': {
        'code': FLAG, 'code-min-lines': WHOLE, 'code-ratio': NUMBER,
        'enable': FLAG, 'exempt-pairs': CHECKED, 'min-words': WHOLE,
        'paraphrase': FLAG, 'paraphrase-min': NUMBER, 'siblings': FLAG,
        'top': WHOLE},
    'review-age': {'*': CHECKED},
    'rules': {'dir': TEXT, 'pointer': TEXT},
    'scopes': {'*': TEXTS},
    'siblings': {'budget': NUMBER, 'exempt': REGEXES, 'fold-heading': TEXT,
                 'required-words': WHOLE, 'suffix': TEXT},
    'skill-files': {
        'allowed-keys': TEXTS, 'banned-keys': TEXTS, 'desc-max-words': WHOLE,
        'frontmatter-keys': TEXTS, 'last-modified': FLAG,
        'listing-cap': WHOLE, 'max-lines': WHOLE_OR_OFF,
        'max-tokens': WHOLE_OR_OFF,
        'needs-cue': Kind('a valid regular expression, or false',
                          lambda value: value is False or _is_regex(value)),
        'needs-cue-tag': TEXT, 'needs-tags': TEXTS, 'rooted-prefixes': TEXTS,
        'when-max-words': WHOLE},
    'skills': {'dirs': TEXTS},
    'summaries': {'dir': TEXT, 'exclude-files': TEXTS,
                  'exclude-underscore': FLAG, 'marker': REGEX,
                  'message': TEXT, 'suffix': TEXT, 'tag': TEXT},
    'symbol-refs': {'enable': FLAG, 'quoted': FLAG},
}
# The sections that can be written as `[[name]]`, once for each entry. Their
# checks report what is wrong in an entry. The value says whether `[name]`
# is the form to suggest.
ARRAYS = {'mirrors': False, 'pins': False, 'review-age': True}


def kind_of(section, key):
    """The Kind of a setting, or None when no built-in check reads it."""
    kinds = SETTINGS.get(section, {})
    return kinds.get(key) or next(
        (kind for pattern, kind in kinds.items() if fnmatchcase(key, pattern)),
        None)


def _shown(value):
    """`value` as TOML writes it, cut short when it is long."""
    text = {True: 'true', False: 'false'}.get(value) \
        if isinstance(value, bool) else None
    text = text or (f'"{value}"' if _is_text(value) else repr(value))
    return text if len(text) <= 60 else text[:57] + '...'


def _old_name(name, names):
    """` (once called ...)` when `name` had another name, or ''."""
    old = next((old for old, new in names.items() if new == name), None)
    return f' (once called {old})' if old else ''


def problems(data):
    """What is wrong with the values in `data`, a parsed config with the
    new names of its sections: one sentence for each section or setting."""
    found = []
    for section, value in data.items():
        if section not in SETTINGS:
            continue
        if not isinstance(value, dict):
            if section in ARRAYS and isinstance(value, list):
                continue
            wanted = (f'[{section}]' if ARRAYS.get(section, True)
                      else f'[[{section}]]')
            found.append(f"{section}{_old_name(section, oldnames.OLD)} is not "
                         f"a table; write its settings under a {wanted} line")
            continue
        for key, setting in value.items():
            kind = kind_of(section, key)
            if kind is None or kind.fits(setting):
                continue
            old = _old_name(key, oldnames.SCOPES) if section == 'scopes' \
                else _old_name(section, oldnames.OLD)
            hint = (f'; did you mean [{_shown(setting)}]?'
                    if _is_text(setting) and kind.fits([setting]) else '')
            found.append(f"[{section}] {key}{old} must be {kind.name}, not "
                         f"{_shown(setting)}{hint}")
    return found

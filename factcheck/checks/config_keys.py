"""config-keys: every section and key in the config is read by factcheck, a
check or a fixer.

A check reads its settings with `cfg.section(name).get(key, default)`, so
when a key is misspelled or renamed, that check runs with its default and
gives no error. `config-keys` reports the key: it compares the
config with the keys that checks and fixers declare with `reads=`
(`registry.check`, `fixers.fixer`), plus the sections factcheck itself
reads (`CORE`). A section or key that is in neither is a finding.

Only the top two levels are compared: a section, and the keys of a
section that is a table or an array of tables. A value nested deeper,
such as a `[docrefs] moved-dirs` table, belongs to the check that reads
it.

A section named after a check or fixer that declares no `reads` is
skipped, because nothing says which keys that plugin reads. A `[caps]`
value of the form `section.key` reads that key, so it counts as read.

The findings are REVIEW, because the check cannot see a read that a plugin
does not declare. A plugin that reads a section not named after it, and
does not declare that, gets a finding for a key it uses.
"""
import difflib
from fnmatch import fnmatchcase

from ..findings import Finding
from .. import fixers, registry
from ..config import CONFIG_FILE
from ..registry import check

# Sections factcheck reads outside any check. `[scopes]` holds scope
# names the user chooses, each with an optional `<name>-exclude`.
CORE = {
    'plugins': ('paths', 'bundled', 'load'),
    'checks': ('disabled',),
    'scopes': ('*',),
}
SEE = ("the checks tables in factcheck's book (book/src/checks.md and "
       "book/src/bundled-plugins.md) for each check's keys; a plugin "
       "declares the keys it reads with @check(..., reads={section: (key, ...)})")


def declared():
    """({section: {pattern, ...}}, {names whose section is open}). The
    second set holds the checks and fixers that declare no `reads`."""
    known = {section: set(keys) for section, keys in CORE.items()}
    open_names = set()
    sources = [(name, entry.reads) for name, entry in registry.registered()]
    sources += [(name, fixers.READS.get(name)) for name in fixers.FIXERS]
    for name, reads in sources:
        if reads is None:
            open_names.add(name)
            continue
        for section, keys in reads.items():
            known.setdefault(section, set()).update(keys)
    return known, open_names


def builtin_sections():
    """The sections that factcheck itself, its checks or its fixers read,
    without those that only a plugin of the repository reads."""
    package = __name__.partition('.')[0] + '.'
    reads = [entry.reads for _, entry in registry.registered()
             if entry.fn.__module__.startswith(package)]
    reads += [fixers.READS.get(name) for name, fn in fixers.FIXERS.items()
              if fn.__module__.startswith(package)]
    return set(CORE).union(*(sections for sections in reads if sections))


def cap_references(caps):
    """(section, key) pairs that `[caps]` values name as `section.key`."""
    if not isinstance(caps, dict):
        return []
    pairs = []
    for value in caps.values():
        if isinstance(value, dict):
            value = value.get('words')
        if isinstance(value, str) and '.' in value:
            section, _, key = value.partition('.')
            pairs.append((section, key))
    return pairs


def keys_of(value):
    """The keys of a section that is a table or an array of tables."""
    if isinstance(value, dict):
        return list(value)
    if isinstance(value, list):
        keys = []
        for table in value:
            if isinstance(table, dict):
                keys += [key for key in table if key not in keys]
        return keys
    return []


def suggestion(name, candidates):
    """`; did you mean X?` for the closest literal candidate, or ''."""
    literal = sorted(item for item in candidates
                     if not any(char in item for char in '*?['))
    close = difflib.get_close_matches(name, literal, n=1)
    return f"; did you mean {close[0]}?" if close else ''


@check('config-keys', order=5, reads={})
def check_config_keys(root, cfg):
    known, open_names = declared()
    for section, key in cap_references(cfg.section('caps')):
        known.setdefault(section, set()).add(key)
    where = str(cfg.source) if cfg.source else CONFIG_FILE
    findings = []
    for section, value in cfg.data.items():
        if section in open_names:
            continue
        if section not in known:
            findings.append(Finding(
                'CONFIG KEY', where,
                f"[{section}] is not a section any check or fixer reads"
                f"{suggestion(section, known)}", review=True, see=SEE))
            continue
        patterns = known[section]
        for key in keys_of(value):
            if any(fnmatchcase(key, pattern) for pattern in patterns):
                continue
            findings.append(Finding(
                'CONFIG KEY', where,
                f"[{section}] {key} is not a key any check or fixer reads"
                f"{suggestion(key, patterns)}", review=True, see=SEE))
    return findings

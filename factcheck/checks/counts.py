"""counts: prose count claims ("all five services", "two of the three web
services") against actual counts.

Someone who adds a service can leave the old number in the prose, and git
does not compare the two. This check does: it extracts the
claim shapes and compares them to a *counter*: a registered Python
function (from a plugin) or a config-declared value
(`total = 5`, or `{ glob = "..." }` counting files). It reads three claim
shapes: "all N <thing>", "all N <class> <thing>" and "M of the N <class>
<thing>". A claim must contain "all" or "of the", so a sentence about the
past such as "three services were removed" is not read as one.

A class is a word before the noun, such as "web", for a group counted
separately. Unless `classes` lists them, every counter except the total is
one, so a config that sets only `total` needs nothing else."""
import re

from ..config import without_symlinks
from ..findings import Finding, at_line
from ..registry import check
from ..textfile import read_text

NUM = (r'(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|'
       r'\d{1,3}(?:,\d{3})+|\d+)')
NUMWORD = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
           'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11,
           'twelve': 12}

# name -> fn(root, cfg) -> int. Plugins add to it. A counter declared in
# the config (an integer, or {glob = ...}) is not in this table.
COUNTERS = {}


def register_counter(name):
    """Decorator registering `fn(root, cfg) -> int` as counter `name`."""
    def register(fn):
        COUNTERS[name] = fn
        return fn
    return register


def _claim_patterns(noun, classes):
    def quoted(word):
        return re.escape(word)
    total = (re.compile(rf'\ball ({NUM}) {quoted(noun)}\b', re.I), 'total')
    if not classes:
        # An empty alternation would match the gap between two spaces.
        return [total]
    cls = '|'.join(quoted(name) for name in classes)
    return [
        # "all five services", "all 4 services" -> the total counter
        total,
        # "all three web services" -> that class's counter
        (re.compile(rf'\ball ({NUM}) ({cls}) {quoted(noun)}\b', re.I),
         'class'),
        # "Two of the three web services" -> N is compared with that class's
        # counter. M is only required not to exceed N, because no counter
        # says what M counts.
        (re.compile(rf'(?<!\d[.,])\b({NUM}) of the ({NUM}) ({cls}) {quoted(noun)}\b',
                    re.I),
         'of-class'),
    ]


def _num(word):
    return NUMWORD.get(word.lower()) or int(word.replace(',', ''))


def _class_counters(settings, total_counter, names):
    """{class: the name of its counter}, all in lowercase. The classes are
    the ones `classes` lists, or else every one the counters define: a
    `<class>-counter` setting, and each counter in `names` that no setting
    names."""
    suffix = '-counter'
    named = {key.removesuffix(suffix).lower(): value.lower()
             for key, value in settings.items()
             if key.endswith(suffix) and key != 'total' + suffix}
    if 'classes' in settings:
        return {name.lower(): named.get(name.lower(), name.lower())
                for name in settings['classes']}
    taken = {total_counter, *named.values()}
    return {**{name: name for name in names if name not in taken}, **named}


def _counter_value(name, root, cfg, configured, plugins):
    # A counter declared in the config wins over a plugin's counter of the
    # same name, because the config value was written for this repo.
    declared = configured.get(name)
    if isinstance(declared, int):
        return declared
    if isinstance(declared, dict) and 'glob' in declared:
        return len(without_symlinks(root.glob(declared['glob']), root))
    if name in plugins:
        return plugins[name](root, cfg)
    return None


@check('counts', order=120,
       reads={'counts': ('noun', 'classes', 'source', 'counters',
                         'total-counter', '*-counter')})
def check_counts(root, cfg):
    settings = cfg.section('counts')
    noun = settings.get('noun', 'hosts')
    # `source` is what a finding says defines the real count.
    source = settings.get('source', '[counts.counters]'
                          if settings.get('counters') else 'the counter')
    configured = {name.lower(): value
                  for name, value in settings.get('counters', {}).items()}
    plugins = {name.lower(): fn for name, fn in COUNTERS.items()}
    total_counter = settings.get('total-counter', 'total').lower()
    class_counters = _class_counters(settings, total_counter,
                                     plugins.keys() | configured.keys())
    classes = list(class_counters)
    counters = {'total': total_counter, **class_counters}

    if not configured and not any(name in plugins for name in counters.values()):
        # With no counter configured or registered, there is nothing to
        # compare the claims with, so the check reports nothing.
        return []
    values = {key: _counter_value(name, root, cfg, configured, plugins)
              for key, name in counters.items()}
    if any(value is None for value in values.values()):
        missing = sorted(key for key, value in values.items()
                         if value is None)
        return [Finding(
            'NO COUNTER', source,
            f"no counter for {', '.join(missing)} -- register one from a "
            f"plugin or declare it under [counts.counters]")]

    findings = []
    for path in cfg.scope('docs'):
        text = read_text(path)
        for rx, kind in _claim_patterns(noun, classes):
            for match in rx.finditer(text):
                where = at_line(path, text, match.start())
                words = [group for group in match.groups()
                         if group is not None]
                if kind == 'total':
                    claimed, actual = _num(words[0]), values['total']
                    if claimed != actual:
                        findings.append(Finding(
                            'STALE', where,
                            f"'{match.group(0)}' says {claimed} {noun} but "
                            f"{source} defines {actual}", sep='    '))
                elif kind == 'class':
                    cls = words[1].lower()
                    claimed, actual = _num(words[0]), values[cls]
                    if claimed != actual:
                        findings.append(Finding(
                            'STALE', where,
                            f"'{match.group(0)}' says {claimed} {cls} {noun} "
                            f"but {source} defines {actual}", sep='    '))
                else:
                    lead = _num(words[0])
                    total, cls = _num(words[1]), words[2].lower()
                    if lead > total:
                        findings.append(Finding(
                            'STALE', where,
                            f"'{match.group(0)}' -- {lead} exceeds {total}",
                            sep='    '))
                    if total != values[cls]:
                        findings.append(Finding(
                            'STALE', where,
                            f"'{match.group(0)}' says {total} {cls} {noun} but "
                            f"{source} defines {values[cls]}", sep='    '))
    return findings

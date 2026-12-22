"""counts: prose count claims ("all five hosts", "two of the three NixOS
hosts") against actual counts.

Someone who adds a host to the roster can leave the old number in the
prose, and git does not compare the two. This check does: it extracts the
claim shapes and compares them to a *counter*: a registered Python
function (from a plugin, e.g. a roster parser) or a config-declared value
(`total = 5`, or `{ glob = "..." }` counting files). It reads three claim
shapes: "all N <thing>", "all N <class> <thing>" and "M of the N <class>
<thing>". A claim must contain "all" or "of the", so a sentence about the
past such as "three hosts were removed" is not read as one."""
import re

from ..config import without_symlinks
from ..findings import Finding, at_line
from ..registry import check
from ..textfile import read_text

NUM = r'(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)'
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
    cls = '|'.join(quoted(name) for name in classes)
    return [
        # "all five hosts", "all 4 hosts" -> the total counter
        (re.compile(rf'\ball ({NUM}) {quoted(noun)}\b', re.I), 'total'),
        # "all three nixos hosts" -> that class's counter
        (re.compile(rf'\ball ({NUM}) ({cls}) {quoted(noun)}\b', re.I),
         'class'),
        # "Two of the three nixos hosts" -> N is compared with that class's
        # counter. M is only required not to exceed N, because no counter
        # says what M counts.
        (re.compile(rf'\b({NUM}) of the ({NUM}) ({cls}) {quoted(noun)}\b',
                    re.I),
         'of-class'),
    ]


def _num(word):
    return NUMWORD.get(word.lower()) or int(word)


def _counter_value(name, root, cfg):
    # A counter declared in the config wins over a plugin's counter of the
    # same name, because the config value was written for this repo.
    declared = cfg.section('counts').get('counters', {}).get(name)
    if isinstance(declared, int):
        return declared
    if isinstance(declared, dict) and 'glob' in declared:
        return len(without_symlinks(root.glob(declared['glob']), root))
    if name in COUNTERS:
        return COUNTERS[name](root, cfg)
    return None


@check('counts', order=120,
       reads={'counts': ('noun', 'classes', 'source', 'counters',
                         'total-counter', '*-counter')})
def check_counts(root, cfg):
    settings = cfg.section('counts')
    noun = settings.get('noun', 'hosts')
    classes = [class_name.lower() for class_name
               in settings.get('classes', ['nixos', 'darwin'])]
    source = settings.get('source', 'hosts.nix')
    counters = {'total': settings.get('total-counter', 'total')}
    counters.update({
        class_name: settings.get(f'{class_name}-counter', class_name)
        for class_name in classes})

    if not (settings.get('counters') or any(name in COUNTERS
                                     for name in counters.values())):
        # With no counter configured or registered, there is nothing to
        # compare the claims with, so the check reports nothing.
        return []
    values = {key: _counter_value(name, root, cfg)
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

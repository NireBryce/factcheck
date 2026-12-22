"""issue-refs: reports a closed issue cited in a sentence that says its
work is still to come.

"Reshaping this repo is tracked in issue 24" goes on describing future
work after issue 24 ships and closes. This check looks up the state of the
issues the docs cite and reports a closed one where the sentence still
speaks of it as not done.

    [issue-refs]
    enable = true
    repo = "owner/name"      # default: the checkout's own, from `gh`
    all = false              # true: every closed reference, pending or not
    foreign = ["name"]       # project names whose "name issue N" is not ours

The check reads these references, outside fenced code: `issue N`, `#N` (not
part of `owner/repo#N`, an HTML entity or a longer token) and an issue or
pull URL into the same repo. A reference is skipped when the word before it
names another project: one with a hyphen, dot or slash in it
(`other-project issue 24`; plain English like `follow-up` and `e.g.`
excepted) or one listed in `foreign`. A sentence reads as pending when it
carries `tracked in`, `see issue`, `until`, `planned`, `TODO`, `pending`,
`not yet`, `future` or `the <words> work`. Every finding is REVIEW: a
reader has to decide whether the sentence is out of date, and a citation
kept as history is fine. A line with `<!-- issue-ok: reason -->` is
skipped.

The check needs `gh`; without it, the run prints a line saying the check
was skipped. Issues that `gh` could not look up are listed in one REVIEW
finding, and the check does not judge the references to them. Each issue is
looked up once per run.
"""
import json
import re
import subprocess

from ..findings import Finding
from ..mdcore import fences
from ..registry import check
from ..textfile import read_text

ISSUE_OK = re.compile(r'<!--\s*issue-ok:[^>]*-->')
REF = re.compile(
    r'(?<![\w/&#-])(?:[Ii]ssues?\s+#?(\d+)|#(\d+))(?![\w-])'
    r'|https://github\.com/([\w.-]+/[\w.-]+)/(?:issues|pull)/(\d+)')
PENDING = re.compile(
    r'\b(?:tracked in|see issue|until|planned|pending|not yet|future)\b'
    r'|\bTODO\b|\bthe [^.]{1,40}? work\b', re.I)
# Hyphenated words that are English, not project names: "follow-up issue".
PLAIN_PREFIXES = frozenset(
    'follow pre non sub long open re co cross half'.split())
ABBREVIATIONS = frozenset(['e.g', 'i.e', 'etc', 'cf', 'vs'])
SENTENCE_END = re.compile(r'(?<=[.!?])\s+')
SEE = ("a closed issue cited as pending: update the sentence to say what "
       "shipped, or mark a citation kept as history <!-- issue-ok: reason -->")


def lookup(root, repo, number):
    """(state, reason) of issue or PR `number`, or None when `gh` cannot
    say. Tests replace this function so they don't call GitHub."""
    result = subprocess.run(
        ['gh', 'api', f'repos/{repo}/issues/{number}'],
        cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return None
    return data.get('state'), data.get('state_reason')


def own_repo(root):
    result = subprocess.run(
        ['gh', 'repo', 'view', '--json', 'nameWithOwner', '-q',
         '.nameWithOwner'], cwd=root, capture_output=True, text=True)
    name = result.stdout.strip()
    return name if result.returncode == 0 and name else None


def other_project(line, start, foreign):
    """True when the word just before offset `start` names another
    project."""
    words = line[:start].split()
    if not words:
        return False
    tok = words[-1].strip('`*_"\'()[]<>,:;.!').lower()
    if tok in foreign:
        return True
    if tok in ABBREVIATIONS or not re.search(r'[-./]', tok):
        return False
    if '-' in tok and not re.search(r'[./]', tok):
        return tok.split('-')[0] not in PLAIN_PREFIXES
    return True


def sentence_around(line, start):
    """The sentence of `line` that holds offset `start`."""
    lo = 0
    for match in SENTENCE_END.finditer(line):
        if match.end() > start:
            return line[lo:match.start()]
        lo = match.end()
    return line[lo:]


@check('issue-refs', order=170, needs=('gh',),
       reads={'issue-refs': ('enable', 'repo', 'all', 'foreign')})
def check_issue_refs(root, cfg):
    settings = cfg.section('issue-refs')
    if not settings.get('enable'):
        return []
    repo = settings.get('repo') or own_repo(root)
    if not repo:
        return [Finding('ISSUE-REFS NEEDS REPO', 'factcheck config',
                        "no [issue-refs] repo and `gh repo view` found none",
                        review=True)]
    every = bool(settings.get('all'))
    foreign = {repo_name.lower()
               for repo_name in settings.get('foreign', [])}
    cache = {}
    failed = set()
    findings = []
    for path in cfg.scope('docs'):
        rel = path.relative_to(root).as_posix()
        for lineno, line, kind in fences.scan_lines(read_text(path)):
            if kind != fences.TEXT or ISSUE_OK.search(line):
                continue
            for match in REF.finditer(line):
                if match.group(3) and match.group(3) != repo:
                    continue            # another repo's issue
                if not match.group(3) and other_project(line, match.start(),
                                                    foreign):
                    continue            # "other-project issue N"
                num = int(match.group(1) or match.group(2) or match.group(4))
                if num not in cache:
                    cache[num] = lookup(root, repo, num)
                got = cache[num]
                if got is None:
                    failed.add(num)
                    continue
                state, reason = got
                if state != 'closed':
                    continue
                sentence = sentence_around(line, match.start())
                if not (every or PENDING.search(sentence)):
                    continue
                why = f" ({reason.replace('_', ' ')})" if reason else ''
                msg = f"#{num} is closed{why}"
                if not every:
                    msg += "; the sentence reads as pending"
                findings.append(Finding('CLOSED ISSUE', f'{rel}:{lineno}', msg,
                                        review=True, see=SEE))
    if failed:
        nums = ', '.join(f'#{number}' for number in sorted(failed))
        findings.append(Finding(
            'ISSUE LOOKUP', 'gh',
            f"could not look up {nums} in {repo}; left unjudged",
            review=True))
    return findings

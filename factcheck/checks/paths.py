"""paths: backticked file mentions in the docs that name no tracked file.

The `links` check covers markdown links, whose targets either exist or do
not. This check covers a filename written in backticks with no link
(`hosts.nix`, `scripts/check`), which is harder for a program to judge:

  - historical names are often kept on purpose, to explain a rename or a
    removal, and will never resolve;
  - docs shorten paths, so a mention matches any tracked path that *ends*
    with it (`checks/links.py` matches `factcheck/checks/links.py`);
    leading `./` and `../` segments are dropped first;
  - some spans aren't this repo's files at all (another project's tree, an
    `owner/repo.sh`-shaped name), and examples name files never meant to
    exist.

So every finding is REVIEW. The check is off by default, because a repo
whose docs keep historical names would get a finding for each one:

    [paths]
    enable = true
    exts = [".py", ".md", ...]        # which backticked names count as files
    ignore = ["^nixpkgs/", "example"] # regexes; a matching mention is skipped

Fenced code is skipped (sample output and tree listings name files
freely). A line carrying `<!-- path-ok: reason -->` is skipped. Matching
is case-sensitive, as git's paths are. The check needs git: only tracked
files count, because an untracked file is missing from every clone. Outside
a git checkout it reports one finding saying so.

Generalized from nixos-configs' wiki_stale_refs.py script.
"""
import re
import subprocess

from ..findings import Finding
from ..gitfiles import NotAGitCheckout, tracked_files
from ..mdcore import fences
from ..registry import check
from ..textfile import read_text

DEFAULT_EXTS = ['.nix', '.py', '.sh', '.md', '.yaml', '.yml', '.json',
                '.toml']
PATH_OK = re.compile(r'<!--\s*path-ok:[^>]*-->')
SEE = ("a backticked name that resolves to no tracked file: a stale "
       "reference after a rename, or a deliberate historical name "
       "(mark it <!-- path-ok: reason -->)")


def mention_rx(exts):
    """A regex for a backticked file name, optionally with a line or range
    after it (`links.py:12`, `x.py:3-9`). Group 1 is the name without the
    line."""
    return re.compile(
        r'`([\w./-]+(?:' + '|'.join(re.escape(ext) for ext in exts) + r'))'
        r'(?::\d+(?:-\d+)?)?`')


def normalize(token):
    """`../flake/doc/foo.md` -> `flake/doc/foo.md`: a path written relative
    to a nested page still suffix-matches the repo-relative tracked one.
    Only leading `.` and `..` segments are dropped, and a leading `/`,
    which is read as the repo root. A `..` in the middle is kept, so such a
    path does not resolve."""
    parts = token.split('/')
    while parts and parts[0] in ('.', '..', ''):
        parts.pop(0)
    return '/'.join(parts)


def resolves(token, tracked, suffixes):
    name = normalize(token)
    return name in tracked or ('/' + name) in suffixes


def all_suffixes(tracked):
    """Every `/tail` of every tracked path, as a set, so looking up a
    mention does not scan every tracked path."""
    out = set()
    for path in tracked:
        parts = path.split('/')
        for depth in range(1, len(parts)):
            out.add('/' + '/'.join(parts[depth:]))
    return out


@check('paths', order=95,
       reads={'paths': ('enable', 'exts', 'ignore')})
def check_paths(root, cfg):
    settings = cfg.section('paths')
    if not settings.get('enable'):
        return []
    rx = mention_rx(settings.get('exts', DEFAULT_EXTS))
    ignore = [re.compile(regex) for regex in settings.get('ignore', [])]
    try:
        tracked = set(tracked_files(root))
    except NotAGitCheckout:
        return [Finding('PATHS NEEDS GIT', str(root),
                        "not a git checkout: `paths` reads git-tracked files",
                        review=True)]
    suffixes = all_suffixes(tracked)
    findings = []
    for path in cfg.scope('docs'):
        rel = path.relative_to(root).as_posix()
        for lineno, line, kind in fences.scan_lines(read_text(path)):
            if kind != fences.TEXT or PATH_OK.search(line):
                continue
            for match in rx.finditer(line):
                tok = match.group(1)
                if any(skipped.search(tok) for skipped in ignore):
                    continue
                if not resolves(tok, tracked, suffixes):
                    findings.append(Finding(
                        'STALE PATH', f'{rel}:{lineno}',
                        f"`{tok}` names no tracked file", review=True,
                        see=SEE))
    return findings

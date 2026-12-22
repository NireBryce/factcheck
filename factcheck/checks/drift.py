"""drift: ranks docs by how much the code they cite has changed since the
doc was dated.

The ranking says which docs to read first in an accuracy audit. For each
doc in the docs scope, the check takes the doc's date: the `dates` check's
last-modified line if one of the first six lines has it with a real date,
and otherwise the file's last commit date. It collects the repo paths the
doc cites (backticked tokens and markdown-link targets that resolve to
tracked files or directories) and counts the commits that touched those
paths after that date. Markdown files are not counted as changes, because
the check measures change in code, not in other docs. A cited directory
shallower than `min-dir-depth` components is skipped as too broad, because
almost any commit touches something under it, and a short name matching
more than one tracked path is skipped as ambiguous.

Every finding is REVIEW: a commit under a cited path doesn't mean the doc
is wrong. The check reports up to `top` docs that have at least
`min-commits` commits, the most changed first. It is off by default:

    [drift]
    enable = true
    top = 10             # how many docs to report
    min-commits = 1      # below this, a doc isn't reported
    min-dir-depth = 3    # cited directories shallower than this are ignored

The check needs git with full history. Outside a checkout, or in a shallow
clone (CI's default checkout), it reports one finding saying so instead of
a count that is missing or too low. A commit on the doc's own date isn't
counted, because the date has no time of day.

Generalized from nixos-configs' doc_drift.py and docscope.py helpers.
"""
import re
import subprocess
from collections import defaultdict

from ..findings import Finding
from ..registry import check
from ..bundled import dates

BACKTICK = re.compile(r"`([^`\n]+)`")
MDLINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
EXTS = (".nix", ".py", ".sh", ".md", ".yaml", ".yml", ".json", ".toml",
        ".just", ".justfile", ".js", ".ts", ".rs", ".go", ".rb")
SEE = ("commits under the paths a doc cites since its date: read the doc "
       "against them first in an accuracy pass; not a claim it is wrong")


def _git(root, *args):
    # quotepath off: a non-ASCII path would otherwise come back as an
    # octal escape that matches no cited token.
    result = subprocess.run(["git", "-C", str(root), "-c", "core.fsmonitor=false",
                        "-c", "core.quotepath=off", *args],
                       capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else ""


def normalize(token):
    return "/".join(part for part in token.split("/")
                    if part not in (".", "..", ""))


class Index:
    """Tracked files and directories, for resolving a cited token."""

    def __init__(self, root):
        self.files = set(_git(root, "ls-files").splitlines())
        self.dirs = {"/".join(name.split("/")[:depth]) for name in self.files
                     for depth in range(1, name.count("/") + 1)}
        self.all = self.files | self.dirs
        self.by_name = {}
        for path in self.all:
            parts = path.split("/")
            for depth in range(len(parts)):
                suffix = "/".join(parts[depth:])
                self.by_name.setdefault(suffix, []).append(path)

    def resolve(self, token):
        """The repo path a cited token names, or None (unknown, ambiguous,
        or a bare word)."""
        name = normalize(token.strip().rstrip("/"))
        name = re.sub(r":\d+(-\d+)?$", "", name)
        if not name or any(char in name for char in " *<>{}$|()=") \
                or name.startswith(("http", "~")):
            return None
        if "/" not in name and not name.endswith(EXTS):
            return None
        if name in self.all:
            return name
        hits = self.by_name.get(name, [])
        return hits[0] if len(hits) == 1 else None


def cited(text, index):
    out = set()
    for rx in (BACKTICK, MDLINK):
        for match in rx.finditer(text):
            path = index.resolve(match.group(1))
            if path:
                out.add(path)
    return out


def change_log(root):
    """{path: {(date, sha)}} for every non-markdown file ever touched."""
    # A NUL marks a commit line: no path can start with one, unlike the
    # `@` that a tracked `@scope/pkg/` path would be mistaken for.
    out = _git(root, "log", "--format=%x00%H %cs", "--name-only",
               "--no-renames")
    hist = defaultdict(set)
    sha = date = None
    for line in out.splitlines():
        if line.startswith("\0"):
            sha, date = line[1:].split()
        elif line and sha and not line.endswith(".md"):
            hist[line].add((date, sha))
    return hist


def rank(root, cfg):
    settings = cfg.section('drift')
    min_depth = settings.get('min-dir-depth', 3)
    index = Index(root)
    hist = change_log(root)
    by_dir = defaultdict(list)
    for changed in hist:
        parts = changed.split("/")
        for depth in range(1, len(parts)):
            by_dir["/".join(parts[:depth])].append(changed)
    date_rx = dates.line_regex(cfg)

    rows = []
    for path in cfg.scope('docs'):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(errors="replace")
        # None for an impossible date
        stated = dates.last_modified(text, date_rx)
        date = stated.isoformat() if stated else _git(
            root, "log", "-1", "--format=%cs", "--", rel).strip()
        if not date:
            continue
        paths = {
            cited_path for cited_path in cited(text, index)
            if cited_path != rel and not cited_path.endswith(".md")
            and (cited_path in index.files
                 or cited_path.count("/") + 1 >= min_depth)}
        commits_under = {}
        for cited_path in paths:
            keys = (by_dir[cited_path] if cited_path in index.dirs
                    else [cited_path])
            commits_under[cited_path] = {
                sha for key in keys
                for commit_date, sha in hist.get(key, ())
                if commit_date > date}
        counts = {cited_path: len(shas)
                  for cited_path, shas in commits_under.items()}
        every_commit = set().union(*commits_under.values())
        busiest = sorted(counts, key=lambda name: (-counts[name], name))[:3]
        rows.append(dict(
            doc=rel, date=date, cited=len(paths), commits=len(every_commit),
            top=[(name, counts[name]) for name in busiest if counts[name]]))
    rows.sort(key=lambda row: (-row["commits"], -row["cited"], row["doc"]))
    return rows


@check('drift', order=160,
       reads={'drift': ('enable', 'min-dir-depth', 'top',
                        'min-commits'),
              'dates': ('line',)})
def check_drift(root, cfg):
    settings = cfg.section('drift')
    if not settings.get('enable'):
        return []
    # Returning no findings here would read as "nothing drifted", so report
    # why the check could not count.
    shallow = _git(root, "rev-parse", "--is-shallow-repository").strip()
    if shallow not in ("true", "false"):
        return [Finding('DRIFT NEEDS GIT', str(root),
                        "not a git checkout: `drift` reads commit history",
                        review=True)]
    if shallow == "true":
        return [Finding('DRIFT NEEDS HISTORY', str(root),
                        "shallow clone: commit counts would be truncated "
                        "(fetch full history, e.g. actions/checkout with "
                        "fetch-depth: 0)", review=True)]
    top, floor = settings.get('top', 10), settings.get('min-commits', 1)
    findings = []
    reported = [row for row in rank(root, cfg) if row["commits"] >= floor]
    for row in reported[:top]:
        paths = ", ".join(f"{name} ({count})" for name, count in row["top"])
        findings.append(Finding(
            'DRIFT', row["doc"],
            f"{row['commits']} commit(s) since {row['date']} under the paths it "
            f"cites; most: {paths}", review=True, see=SEE))
    return findings

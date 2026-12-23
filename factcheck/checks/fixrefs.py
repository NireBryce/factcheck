"""fix-refs: rewrite references to files and directories you just moved
with `git mv`. It is a fixer, not a check: it writes files and is never
part of `factcheck check`.

  factcheck fix-refs apply   [OLD=NEW ...]
  factcheck fix-refs dry-run [OLD=NEW ...]

Run it after the moves, with the renames staged. It reads the renames from
`git diff --cached -M HEAD`, adds any `OLD=NEW` pairs (repo-relative
paths, for a move git did not detect), and rewrites, in every tracked text
file:

  markdown links    `[t](path)`, `[t](<path>)`, `[ref]: path`. The target is
                    resolved against the file's OLD location, mapped, and
                    re-relativised from its NEW one, so a link in a file that
                    moved is fixed even when its target stayed put (and the
                    reverse). Fragments are kept; links to anything that did
                    not exist at HEAD, and URLs, are left alone. Visible text
                    that was the old target (`[../a.md](../a.md)`) follows it.
  bare paths        a moved repo-relative path written out in prose, code or
                    a script (`docs/hosts.md`, `$root/docs/scripts/x.py`,
                    `../../docs/x.md`). Not matched when preceded by another
                    path segment, so `site/docs/x.md` is not `docs/x.md`.
                    Directories are inferred: a directory whose every file
                    moved to one common new location maps as a whole.

It does not rewrite paths that a program builds from pieces. It prints
those as `REVIEW` lines, because a move can break them while the link
checks still pass:

  - in a .py, .sh, .bash, .just, .justfile or .nix file, a quoted
    segment of a moved path next to a path join (`root / 'docs' /
    'categories'`, `os.path.join(x, "scripts")`). Only segments of 4 or
    more characters that do not end in .md, .py, .sh or .nix are looked
    for, because other names match too much unrelated code.
  - in a moved script, anything that finds the repo root by counting
    directories up (`parents[2]`, `dirname`, `BASH_SOURCE`, `..`): the script
    is now at a different depth

Do not run it twice when a NEW path is also another move's OLD path (a swap
or a chain): the second run would map the path again. Run it once and
review the diff. `dry-run` lists what would change and writes nothing.

Config (`[fix-refs]`): `exclude = ["vendor/**", ...]`, fnmatch globs of
tracked files never rewritten.

Adapted from nixos-configs' move_refs.py helper.
"""
import fnmatch
import pathlib
import posixpath
import re
import subprocess

from ..fixers import fixer
from ..textfile import read_text, split_lines

USAGE = "usage: factcheck fix-refs apply|dry-run [OLD=NEW ...]\n"


def git(root, *args):
    # With quotepath on, git prints a non-ASCII path as a quoted octal
    # escape, which matches no file, so its references would not be
    # rewritten.
    return subprocess.run(["git", "-C", root, "-c", "core.quotepath=off",
                           *args], check=True,
                          capture_output=True, text=True).stdout


def staged_renames(root):
    ren = {}
    renames = git(root, "diff", "--cached", "-M", "--name-status", "HEAD")
    for line in renames.splitlines():
        parts = line.split("\t")
        if parts[0].startswith("R"):
            ren[parts[1]] = parts[2]
    return ren


def infer_dirs(ren, old_files):
    """{old dir: new dir} for each directory where every file under it at
    HEAD was renamed to the same relative place under the new one."""
    cands = set()
    for old, new in ren.items():
        old_dir, new_dir = posixpath.dirname(old), posixpath.dirname(new)
        while old_dir and new_dir:
            cands.add((old_dir, new_dir))
            old_dir = posixpath.dirname(old_dir)
            new_dir = posixpath.dirname(new_dir)
    dirs = {}
    for old_dir, new_dir in cands:
        under = [name for name in old_files if name.startswith(old_dir + "/")]
        if under and all(ren.get(name) == new_dir + name[len(old_dir):]
                         for name in under):
            dirs[old_dir] = new_dir
    # Keep only the outermost directories, which cover the ones inside them.
    return {old_dir: new_dir for old_dir, new_dir in dirs.items()
            if not any(old_dir != other and old_dir.startswith(other + "/")
                       for other in dirs)}


class Mapper:
    def __init__(self, ren, dirs):
        self.ren, self.dirs = ren, dirs

    def new(self, path):
        if path in self.ren:
            return self.ren[path]
        for old_dir, new_dir in self.dirs.items():
            if path == old_dir or path.startswith(old_dir + "/"):
                return new_dir + path[len(old_dir):]
        return path


LINK = re.compile(r"(\]\()(<[^>\n]+>|[^)\s]+)(\))")
REFDEF = re.compile(r"^(\[[^\]\n]+\]:\s*)(<[^>\n]+>|\S+)", re.M)
SKIP_TARGET = re.compile(r"^(?:[a-z][a-z0-9+.\-]*:|#|/)", re.I)


def fix_target(raw, old_dir, new_dir, old_exists, mapper):
    angle = raw.startswith("<")
    tgt = raw[1:-1] if angle else raw
    if SKIP_TARGET.match(tgt):
        return raw
    path, sep, frag = tgt.partition("#")
    if not path:
        return raw
    old = posixpath.normpath(posixpath.join(old_dir, path))
    if not old_exists(old):
        return raw
    rel = posixpath.relpath(mapper.new(old), new_dir or ".")
    if path.endswith("/"):
        rel += "/"
    out = rel + sep + frag
    return f"<{out}>" if angle else out


def fix_links(text, old_dir, new_dir, old_exists, mapper):
    """Rewrite link targets; returns (text, {old_target: new_target})."""
    changed = {}

    def one(raw):
        new = fix_target(raw, old_dir, new_dir, old_exists, mapper)
        if new != raw:
            old_path = raw.strip("<>").partition("#")[0]
            changed[old_path] = new.strip("<>").partition("#")[0]
        return new
    text = LINK.sub(
        lambda match: match.group(1) + one(match.group(2)) + match.group(3),
        text)
    text = REFDEF.sub(lambda match: match.group(1) + one(match.group(2)), text)
    return text, changed


def fix_visible(text, changed):
    """`[old](new)` -> `[new](new)` where the visible text was the old target."""
    if not changed:
        return text

    def sub(match):
        tick, vis, tgt = match.group(1), match.group(2), match.group(3)
        frag = match.group(4) or ""
        if changed.get(vis) == tgt.strip("<>"):
            return f"[{tick}{tgt.strip('<>')}{tick}]({match.group(3)}{frag})"
        return match.group(0)
    return re.sub(r"\[(`?)([^\]\s`]+)\1\]\((<?[^)\s#>]+>?)(#[^)\s]*)?\)", sub, text)


def bare_regex(keys):
    longest_first = sorted(keys, key=len, reverse=True)
    alts = "|".join(re.escape(key) for key in longest_first)
    # Either a recognised prefix (`$root/`, `${root}/`, `../`, `./`) or the
    # start of a path: not preceded by a path character.
    return re.compile(
        r"(?:(?P<pre>\$\{\w+\}/|\$\w+/|(?:\.\./)+|\./)|(?<![\w.\-/]))"
        r"(?P<path>" + alts + r")(?![\w\-]|\.\w)")


def fix_bare(text, rx, mapper):
    if not rx:
        return text
    return rx.sub(
        lambda match: ((match.group("pre") or "")
                       + mapper.new(match.group("path"))),
        text)


def segment_review(text, name, segments):
    """A REVIEW line for each line that builds a moved path from quoted
    pieces."""
    out = []
    for lineno, line in enumerate(split_lines(text), 1):
        for seg in segments:
            if re.search(rf"""(?:/|join\(|,)\s*['"]{re.escape(seg)}['"]""", line) or \
               re.search(rf"""['"]{re.escape(seg)}['"]\s*(?:/|,)""", line):
                out.append(f"REVIEW {name}:{lineno}: builds a moved path "
                           f"from '{seg}': {line.strip()[:110]}")
                break
    return out


DEPTH = re.compile(r"parents\[\d+\]|\.parent\.parent|os\.path\.dirname|dirname\b"
                   r"|BASH_SOURCE|\$0\b|__file__|\.\./")


@fixer('fix-refs', usage=USAGE, reads={'fix-refs': ('exclude',)})
def fix_refs(root, cfg, args):
    """Returns 0 on success, 2 on a usage error or when there is nothing to
    map (no staged renames and no OLD=NEW): a success there would read as
    "nothing referenced the moved files"."""
    mode, pairs = args[0], args[1:]
    if mode not in ('apply', 'dry-run'):
        print(USAGE, end='')
        return 2
    dry_run = mode == 'dry-run'
    exclude = cfg.section('fix-refs').get('exclude', [])
    try:
        # The repo's top level, not the cwd: from a subdirectory, git
        # would list paths relative to it.
        root = git(str(root), "rev-parse", "--show-toplevel").strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"fix-refs: {root} is not inside a git repository")
        return 2
    if subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q",
                       "HEAD"], capture_output=True).returncode != 0:
        print("fix-refs: needs at least one commit (renames are read "
              "against HEAD)")
        return 2
    try:
        return _fix_refs(root, exclude, pairs, dry_run)
    except subprocess.CalledProcessError as error:
        print(f"fix-refs: git failed: {(error.stderr or '').strip()}")
        return 2


def _requested_renames(root, pairs):
    """{old path: new path} from the staged renames and the OLD=NEW
    `pairs`, or None, after printing why, when a pair is malformed or there
    is nothing to map."""
    ren = staged_renames(root)
    for pair in pairs:
        old, _, new = pair.partition("=")
        if not new:
            print(f"fix-refs: OLD=NEW wanted, got {pair!r}")
            return None
        ren[old] = new
    if not ren:
        print("fix-refs: no staged renames (git mv first) and no OLD=NEW")
        return None
    return ren


def _parent_dirs(files):
    """Every directory that holds one of `files`, at any depth."""
    dirs = set()
    for name in files:
        parent = posixpath.dirname(name)
        while parent:
            dirs.add(parent)
            parent = posixpath.dirname(parent)
    return dirs


def _text_files(root, exclude):
    """Yields (name, path, text) for each tracked file that can be
    rewritten: not excluded, not a symlink, on disk and UTF-8 text."""
    for name in git(root, "ls-files").splitlines():
        if any(fnmatch.fnmatch(name, glob) for glob in exclude):
            continue
        path = pathlib.Path(root, name)
        if path.is_symlink() or not path.is_file():
            continue
        try:
            text = read_text(path)
        except UnicodeDecodeError:
            continue
        yield name, path, text


def _depth_review(text, name):
    """A REVIEW line for each line of a moved script that may count
    directories up to find the repo root."""
    return [f"REVIEW {name}:{lineno}: moved script, "
            f"depth-sensitive? {line.strip()[:110]}"
            for lineno, line in enumerate(split_lines(text), 1)
            if DEPTH.search(line)]


def _report(ren, dirs, changed_files, review, dry_run):
    verb = "would rewrite" if dry_run else "rewrote"
    print(f"fix-refs: {verb} {len(changed_files)} file(s); "
          f"{len(ren)} renamed path(s), {len(dirs)} whole-directory move(s)")
    if dry_run:
        for name in changed_files:
            print(f"  {name}")
    for line in review:
        print(line)
    if review:
        print(f"fix-refs: {len(review)} line(s) above build paths in code; "
              f"the link check cannot see these, read each.")


def _fix_refs(root, exclude, pairs, dry_run):
    ren = _requested_renames(root, pairs)
    if ren is None:
        return 2
    at_head = git(root, "ls-tree", "-r", "HEAD", "--name-only")
    old_files = set(at_head.splitlines())
    old_paths = old_files | _parent_dirs(old_files)
    dirs = infer_dirs(ren, old_files)
    mapper = Mapper(ren, dirs)
    old_name_of = {new: old for old, new in ren.items()}
    moved = set(ren) | set(dirs)
    bare_rx = bare_regex(moved)
    moved_segments = {
        base for base in (posixpath.basename(path) for path in moved)
        if len(base) >= 4 and not base.endswith((".md", ".py", ".sh", ".nix"))}

    changed_files, review = [], []
    for name, path, text in _text_files(root, exclude):
        old_name = old_name_of.get(name, name)
        out, changed = fix_links(
            text, posixpath.dirname(old_name), posixpath.dirname(name),
            lambda path: path in old_paths, mapper)
        out = fix_visible(out, changed)
        out = fix_bare(out, bare_rx, mapper)
        if out != text:
            changed_files.append(name)
            if not dry_run:
                path.write_text(out, encoding="utf-8")
        if name.endswith((".py", ".sh", ".bash", ".just", ".justfile", ".nix")):
            review += segment_review(out, name, moved_segments)
        if name in old_name_of and name.endswith((".py", ".sh", ".bash")):
            review += _depth_review(out, name)
    _report(ren, dirs, changed_files, review, dry_run)
    return 0

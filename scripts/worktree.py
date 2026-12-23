#!/usr/bin/env python3
"""Create and clean up the per-task worktrees of skill `use-a-worktree`.

  worktree.py new <branch> [<base>] [--root DIR]
  worktree.py prune [--yes] [--root DIR] [--min-age MIN] [--depth N]

ROOT is where agent worktrees live: --root, else $AGENT_SCRATCH, else
`<main checkout>/.claude/worktrees`. That default is inside the repo
(gitignored), which is what lets Claude Code's EnterWorktree switch the
session into it, and it is the same directory from the main checkout and
from any linked worktree, so `prune` finds what `new` made whichever one
it runs in.

`new`: `git fetch origin`, then `git worktree add ROOT/wt-<name> -b
<branch> <base>` (base default origin/experimental), where <name> is the branch
minus its first `feat/`-style component, remaining `/` as `-`. Prints
only the absolute path, so `cd "$(scripts/worktree.py new feat/x)"`
works. Refuses when the branch exists (locally or on origin) or the path
does.

`prune`: every linked worktree of this repo named ROOT/wt-* (what `new`
makes) -- never the main checkout, never anything outside ROOT, never
another tool's worktree under ROOT (Claude Code's subagent worktrees can
live there, and one may belong to a running session), never the worktree
it runs in, never a locked one, never one on experimental, main or master. One line
each: clean/dirty, branch (or detached), how far ahead of origin/experimental it
is and whether those commits landed there, and whether origin still has
the branch. Removable when clean AND one of:
  - landed: >= 1 commit ahead and every non-merge one's patch-id is in
    origin/experimental's last --depth commits (so a rebased or cherry-picked
    landing counts); or 0 ahead and gh records a MERGED PR from the
    branch whose head commit is exactly the branch's tip (a
    merge-commit landing leaves the branch an ancestor of experimental, with
    nothing for patch-id to match; the name alone is not enough, since
    a new branch can reuse a merged one's name); or detached and 0
    ahead (what `ship.py land` leaves behind);
  - fresh: 0 ahead, never pushed.
  A worktree on a branch with 0 ahead is removed only when also
  untouched for --min-age minutes (default 60), whichever of the above
  it meets: another session's brand-new worktree looks exactly like an
  abandoned or landed one until its first commit; the age limit protects it.
Without --yes it prints what it would do and deletes nothing. With --yes it
runs `git worktree remove` without --force, so git checks for changes
again, and then `git branch -D` on the branch. It uses -D because -d tests
for a merge into HEAD or the upstream, which depends on where this runs,
and refuses every branch that landed by rebase. The tests above are what
make -D safe. Exit: 0; 1 on a refusal or a failed removal; 2 on usage.

Adapted from nixos-configs' .agents/scripts/worktree.py, with the
patch-id and PR-record helpers of its flake/scripts/branches.py inlined.
Stdlib only; tested by tests/test_worktree.py.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

BASE = "origin/experimental"
PROTECTED = {"experimental", "main", "master"}


def git(*args, cwd=None, check=True):
    result = subprocess.run(
        ["git", *([] if cwd is None else ["-C", str(cwd)]), *args],
        capture_output=True, text=True)
    if check and result.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout.strip() if check else result


def root_of(args):
    root_arg = args.root or os.environ.get("AGENT_SCRATCH")
    if not root_arg:
        common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
        root_arg = Path(common).parent / ".claude" / "worktrees"
    return Path(os.path.realpath(root_arg))


def dir_name(branch):
    rest = branch.split("/", 1)[1] if "/" in branch else branch
    return "wt-" + rest.replace("/", "-")


def fetch():
    result = subprocess.run(["git", "fetch", "-q", "--prune", "origin"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        print(f"warning: git fetch origin failed: {result.stderr.strip()}",
              file=sys.stderr)


def cmd_new(args):
    root = root_of(args)
    path = root / dir_name(args.branch)
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", args.branch) or git(
            "check-ref-format", "--branch", args.branch,
            check=False).returncode:
        sys.exit(f"refusing: {args.branch!r} is not a usable branch name")
    fetch()
    for ref in (f"refs/heads/{args.branch}",
                f"refs/remotes/origin/{args.branch}"):
        if git("rev-parse", "-q", "--verify", ref, check=False).returncode == 0:
            sys.exit(f"refusing: {ref} already exists")
    if path.exists() or path.is_symlink():
        sys.exit(f"refusing: {path} already exists")
    root.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(["git", "worktree", "add", "-q", str(path), "-b",
                             args.branch, args.base],
                            capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"git worktree add failed:\n{result.stderr.strip()}")
    print(path)
    return 0


# ---- landed? -----------------------------------------------------------

def patch_id(commit):
    """The diff's identity, stable across rebase. None for a merge commit,
    which `git patch-id` gives nothing for."""
    show = subprocess.run(["git", "show", commit], capture_output=True,
                          text=True)
    pid = subprocess.run(["git", "patch-id", "--stable"], input=show.stdout,
                         capture_output=True, text=True)
    fields = pid.stdout.split()
    return fields[0] if fields else None


def trunk_patch_ids(depth):
    ids = set()
    for commit in git("log", "--format=%H", f"-{depth}", BASE).splitlines():
        patch = patch_id(commit)
        if patch:
            ids.add(patch)
    return ids


def pr_merged(branch, tip):
    """True when gh records a MERGED PR from `branch` whose head commit is
    exactly `tip`. The name alone is not enough: a new branch can reuse the
    name of one merged long ago, and its tip, cut from origin/experimental,
    then has that old head as an ancestor. Returns False when there is no
    PR, gh fails or its output can't be read, so the worktree is kept."""
    result = subprocess.run(["gh", "pr", "list", "--head", branch, "--state",
                             "all", "--json", "number,state,headRefOid"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        return False
    try:
        return any(pr.get("state") == "MERGED" and pr.get("headRefOid") == tip
                   for pr in json.loads(result.stdout or "[]"))
    except (ValueError, AttributeError, TypeError):
        return False


class Landed:
    """The patch-ids of origin/experimental's commits, computed on first
    use."""

    def __init__(self, depth):
        self.depth, self.ids = depth, None

    def check(self, commits):
        if self.ids is None:
            self.ids = trunk_patch_ids(self.depth)
        pids = [patch_id(commit) for commit in commits]
        readable = [patch for patch in pids if patch]
        # Merge commits have no patch-id. A branch with only merge commits
        # can't be verified, so it does not count as landed.
        return bool(readable) and all(patch in self.ids for patch in readable)


# ---- prune -------------------------------------------------------------

def linked_worktrees():
    """[{path, branch|None, locked, prunable}] for linked worktrees."""
    rows, cur = [], None
    for line in git("worktree", "list", "--porcelain").splitlines() + [""]:
        if line.startswith("worktree "):
            cur = dict(path=line[9:], branch=None, locked=False,
                       prunable=False)
        elif cur is None:
            continue
        elif line.startswith("branch refs/heads/"):
            cur["branch"] = line[len("branch refs/heads/"):]
        elif line.startswith("locked"):
            cur["locked"] = True
        elif line.startswith("prunable"):
            cur["prunable"] = True
        elif line == "":
            rows.append(cur)
            cur = None
    return rows[1:]  # the first entry is always the main checkout


def age_minutes(path):
    """Minutes since the worktree's HEAD/index last changed."""
    gitdir = Path(git("rev-parse", "--absolute-git-dir", cwd=path))
    times = [os.path.getmtime(git_file)
             for git_file in (gitdir / "HEAD", gitdir / "index")
             if git_file.exists()]
    return (time.time() - max(times)) / 60 if times else 0


def verdict(worktree, landed, min_age):
    """-> (removable, description)."""
    path, branch = worktree["path"], worktree["branch"]
    if branch in PROTECTED:
        # prune deletes the branch with -D after removing the worktree, and
        # a merged promotion PR has `experimental` as its head, so
        # pr_merged can return True for a protected branch.
        return False, f"protected branch {branch}; never pruned"
    dirty = bool(git("status", "--porcelain", cwd=path))
    ahead = git("rev-list", f"{BASE}..HEAD", cwd=path).split()
    pushed = branch is not None and git(
        "rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}",
        check=False).returncode == 0
    if ahead:
        why = "landed" if landed.check(ahead) else "NOT landed"
    elif branch is None:
        why = "landed"  # detached at or behind origin/experimental: nothing to lose
    else:
        # Nothing ahead: the age guard applies to every verdict that could
        # remove it, the PR record included.
        age = age_minutes(path)
        young = (f", but touched {age:.0f}m ago (< --min-age {min_age:g})"
                 if age < min_age else "")
        tip = git("rev-parse", "HEAD", cwd=path)
        if pr_merged(branch, tip):
            why = "landed (PR merged)" + young
        elif not pushed:
            why = "fresh" + young
        else:
            why = "pushed, nothing ahead"
    desc = (f"{'dirty' if dirty else 'clean'}  {branch or '(detached)'}  "
            f"{len(ahead)} ahead, {why}; "
            + ("on origin" if pushed else "not on origin"))
    ok = not dirty and why in ("landed", "landed (PR merged)", "fresh")
    return ok, desc


def cmd_prune(args):
    root = root_of(args)
    here = os.path.realpath(git("rev-parse", "--show-toplevel"))
    fetch()
    landed = Landed(args.depth)
    todo, candidates = [], 0
    for worktree in linked_worktrees():
        real = os.path.realpath(worktree["path"])
        if (os.path.dirname(real) != str(root)
                or not os.path.basename(real).startswith("wt-")):
            continue
        candidates += 1
        if worktree["prunable"]:
            print(f"keep    {worktree['path']}  missing on disk"
                  " (git worktree prune clears it)")
            continue
        if worktree["locked"] or real == here:
            print(f"keep    {worktree['path']}  "
                  + ("locked" if worktree["locked"]
                     else "the worktree this runs in"))
            continue
        ok, desc = verdict(worktree, landed, args.min_age)
        print(f"{'remove' if ok else 'keep  '}  {worktree['path']}  {desc}",
              flush=True)
        if ok:
            todo.append(worktree)
    if not candidates:
        print(f"no linked worktrees under {root}")
        return 0
    if not todo:
        print("\nnothing to remove")
        return 0
    if not args.yes:
        print(f"\n{len(todo)} removable; nothing done. Re-run with --yes.")
        return 0
    failed = 0
    for worktree in todo:
        result = git("worktree", "remove", worktree["path"], check=False)
        if result.returncode:
            failed += 1
            print(f"FAILED  git worktree remove {worktree['path']}:"
                  f" {result.stderr.strip()}")
            continue
        print(f"removed {worktree['path']}")
        if worktree["branch"]:
            result = git("branch", "-D", worktree["branch"], check=False)
            print(f"deleted branch {worktree['branch']}"
                  if result.returncode == 0 else
                  f"FAILED  git branch -D {worktree['branch']}:"
                  f" {result.stderr.strip()}")
            failed += bool(result.returncode)
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="worktree.py",
                                 description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    root_help = ("directory for worktrees (default $AGENT_SCRATCH, else"
                 " <main checkout>/.claude/worktrees)")
    subparser = sub.add_parser(
        "new", help="create ROOT/wt-<name> on a new branch from origin/experimental")
    subparser.add_argument("branch", help="new branch name, such as feat/x")
    subparser.add_argument("base", nargs="?", default=BASE,
                           help=f"start point (default {BASE})")
    subparser.add_argument("--root", help=root_help)
    subparser.set_defaults(fn=cmd_new)
    subparser = sub.add_parser(
        "prune", help="list removable wt-* worktrees under ROOT; remove them with --yes")
    subparser.add_argument("--yes", action="store_true",
                           help="remove them; without it, only print what would go")
    subparser.add_argument("--root", help=root_help)
    subparser.add_argument("--min-age", type=float, default=60, metavar="MIN",
                           help="keep a worktree with no commits ahead until it"
                                " has been untouched this many minutes (default 60)")
    subparser.add_argument("--depth", type=int, default=400,
                           help="how many origin/experimental commits to search"
                                " for matching patch ids (default 400)")
    subparser.set_defaults(fn=cmd_prune)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())

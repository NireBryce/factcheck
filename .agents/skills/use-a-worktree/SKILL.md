---
name: use-a-worktree
description: Sets up an isolated git worktree so work doesn't happen in the shared checkout.
when_to_use: Before any task that will branch, commit, merge or check out, at the first git command that moves a branch or changes what's checked out.
---

# Working in a worktree

## Applies to

Use this the first time in a session that you are about to run a git
command that changes what is checked out or where a branch points:
`checkout -b`, `commit`, `merge`, `branch -f` or `branch -d`. It is not
needed for read-only work such as reading files, grepping, or running
`scripts/check` on what is already checked out.

Stay in the shared checkout when:

- the user names it or tells you to work there;
- the task is about the shared checkout's own state;
- you already created a worktree for this branch earlier in the
  conversation (use one worktree per task, not one per command).

## Why

Several sessions can work in the same repository at once. If they share
one checkout, each sees the others' checkouts, commits and branch
deletions while its own task is in progress: files change back, the
current branch changes, and `git branch -f` fails because the branch is
checked out in another session's directory. A git worktree is a second
working directory for the same repository. It has its own files and its
own `HEAD`, and shares everything else: branches, objects, and the list
shown by `git worktree list`.

## How

**Subagents under Claude Code:** pass `isolation: "worktree"` to the
Agent tool. This requires `.claude/` to be a real directory rather than
a symlink, which it is in this repository.

**Create a worktree** based on `origin/experimental`:

```sh
scripts/worktree.py new <branch> [--root <dir>]
```

The script fetches from origin. It refuses if the branch already exists
locally or on `origin`, or if the target path exists. It then runs
`git worktree add <root>/wt-<name> -b <branch> origin/experimental`, where
`<name>` is the branch name without its type prefix (such as `feat/`),
and prints only the new path. `<root>` defaults to `$AGENT_SCRATCH` if
that is set, and otherwise to `.claude/worktrees/` inside the shared
checkout (which git ignores). If `$AGENT_SCRATCH` is set, the worktree
is created there, and `EnterWorktree` below needs that path. To do the
same by hand:

```sh
git -C <repo> fetch origin
git -C <repo> worktree add <root>/wt-<name> -b <branch> origin/experimental
```

Before running anything that changes state, confirm you are in the
worktree with `git -C <path> status -sb`.

**Under Claude Code, enter the worktree so you don't have to give its
path on every command.** The Bash tool keeps a `cd` between calls only
inside the session's working directories. The scratch directory is
outside them, so a worktree there needs `git -C <path>` or an absolute
path on every command. Instead, create the worktree under the default
`.claude/worktrees/` and switch the session into it with the
`EnterWorktree` tool (it is a deferred tool; load it with `ToolSearch`
`select:EnterWorktree,ExitWorktree`):

```text
EnterWorktree path=<repo>/.claude/worktrees/wt-<name>
```

After that, plain `git`, `scripts/check` and `gh` commands run in the
worktree. Don't use `EnterWorktree name=...` for work you will ship: it
creates a branch called `worktree-<name>` from the harness's own base,
rather than your branch from `origin/experimental`. `ExitWorktree` does not
remove a worktree that was entered with `path`, so call it with
`action: "keep"` and clean up as described below. In other harnesses,
or with a shell tool that resets the working directory between calls,
use `git -C <path>` and absolute paths.

**Give `worktree add` an absolute path.** `git -C <repo> worktree add
<path>` resolves a relative `<path>` against `<repo>`, not against your
shell's current directory, so `git -C wt-a worktree add wt-b` creates
`wt-b` inside `wt-a`. An unset variable in the path also causes
problems: `"$S/wt-b"` with `$S` empty becomes `/wt-b`. Echo the variable
first, and check `git worktree list` afterwards to see where the
worktree was created.

**If you already edited files in the shared checkout**, move the edits
to the worktree instead of committing in the shared checkout. Do this
only when every modified path is yours:

```sh
git -C <repo> status --short     # if anything isn't yours, stop and ask
git -C <repo> diff > <scratch>/x.patch   # run `git add -N` on new files first
git -C <worktree> apply <scratch>/x.patch
git -C <repo> stash push -m "<what>"     # drop this once the worktree has the changes
```

To clear the shared checkout's copies, use the stash, as above.
`.agents/hooks/git-guard-pretooluse.sh` denies `git checkout -- <paths>`
over uncommitted changes, asks before `git restore` onto the working
tree, does not gate `git stash push`, and asks before `git stash drop`
because a drop cannot be undone. The patch file and the worktree still
hold the edits after the drop.

**To check a commit without moving any branch**, use
`git worktree add --detach <path> <sha>`.

**When a hook runs git inside a worktree**, use `git -C "$repo_root"`
rather than `cd` combined with clearing the variables git exports. In a
linked worktree a hook inherits `GIT_DIR` without `GIT_WORK_TREE`, so git
takes the current directory as the top of the working tree, and after a
`cd` into a subdirectory `git add` records files under the wrong path.
Clearing every variable also clears `GIT_INDEX_FILE`. During
`git commit -a` or `git commit -- <paths>`, which `scripts/ship.py commit`
uses, `git add` in the hook then fails, because the commit holds the lock
on the index.

**Clean up** once the work has been merged or abandoned:

```sh
scripts/worktree.py prune            # lists what it would remove; removes nothing
scripts/worktree.py prune --yes
```

`prune` only considers the `wt-*` worktrees that `new` creates under its
root, so a subagent worktree the harness put in the same place is left
alone. It removes a worktree only when the worktree has no uncommitted
changes and either:

- its work is on `origin/experimental`: matched by patch id, by a merged PR whose
  head commit is the branch's tip, or because it is detached with no
  commits ahead of `origin/experimental`; or
- it is fresh: no commits ahead, and never pushed.

A branch with no commits ahead is also kept until it has been untouched
for `--min-age` minutes (60 by default). `prune` never touches the shared
checkout, the worktree it runs in, a locked worktree, or one on `experimental`, `main`
or `master`. To clean up by hand:

```sh
git -C <repo> worktree remove <path>   # refuses if there are changes; check what they are
git -C <repo> branch -d <branch>     # fails while a worktree has the branch checked out
```

At the start of a session, look at `git worktree list`; the
session-start hook prints it. Don't remove a worktree you don't
recognize without first checking `git -C <path> status`, because it may
belong to another session that is still running.

## See also

- `ship`: step 1 uses temporary detached worktrees.
- Adapted from nixos-configs' `use-a-worktree` skill; `scripts/worktree.py`
  is adapted from that repository's script of the same name.

---
name: use-a-worktree
description: Sets up an isolated git worktree so work doesn't happen in the shared checkout.
when_to_use: Before any task that will branch, commit, merge or check out, at the first git command that moves a branch or changes what's checked out.
---

# Working in a worktree

## Applies to

The first time in a session that you are about to run a git command
that changes what is checked out or what a branch points at: `checkout
-b`, `commit`, `merge`, `branch -f`/`-d`. Not for read-only work:
reading files, running `scripts/check` on what is checked out, grepping.

Stay in the shared checkout when:

- the user names it or says to work there;
- the task is about the shared checkout's own state;
- you already made a worktree for this branch earlier in the
  conversation (one per task, not one per command).

## Why

Two sessions sharing one checkout see each other's `checkout`, commits
and branch deletions mid-task: files revert, branches change underneath,
and `git branch -f` fails because the branch is checked out in the other
session's directory. A worktree has its own directory and `HEAD` and
shares everything else (branches, objects, `git worktree list`).

## How

**Subagents under Claude Code:** pass `isolation: "worktree"` to the
Agent tool. That needs `.claude/` to be a real directory, which it is
here.

**Create**, based on `origin/main`:

```sh
scripts/worktree.py new <branch> [--root <dir>]
```

It fetches, refuses a branch that exists locally or on `origin` or a
path that exists, runs `git worktree add <root>/wt-<name> -b <branch>
origin/main` (`<name>` is the branch minus its `feat/`-style prefix),
and prints only the path. `<root>` defaults to `$AGENT_SCRATCH`, else
the shared checkout's `.claude/worktrees/` (gitignored); with
`$AGENT_SCRATCH` set, the worktree lands there instead, and
`EnterWorktree` below needs that path. Manual fallback:

```sh
git -C <repo> fetch origin
git -C <repo> worktree add <root>/wt-<name> -b <branch> origin/main
```

Verify you are in it (`git -C <path> status -sb`) before anything that
changes state.

**Claude Code: enter the worktree instead of typing its path on every
call.** The Bash tool keeps a `cd` between calls only inside the
session's working directories, and the scratchpad is outside them, so a
scratchpad worktree needs `git -C <path>` or an absolute path on every
command. Create it under the default `.claude/worktrees/`, then switch
the session into it with the `EnterWorktree` tool (deferred: load it
with `ToolSearch` `select:EnterWorktree,ExitWorktree`):

```text
EnterWorktree path=<repo>/.claude/worktrees/wt-<name>
```

After that, bare `git`, `scripts/check` and `gh` run in the worktree.
Don't use `EnterWorktree name=...` for shipping work: it creates a
`worktree-<name>` branch off the harness's own base, not your branch off
`origin/main`. A worktree entered with `path` is not removed by
`ExitWorktree`: call it with `action: "keep"`, then clean up as below.
Other harnesses, and a shell tool that resets cwd between calls: use
`git -C <path>` and absolute paths.

**Give `worktree add` an absolute path.** `git -C <repo> worktree add
<path>` resolves a relative `<path>` against `<repo>`, not your shell's
directory: `git -C wt-a worktree add wt-b` puts `wt-b` inside `wt-a`. An
unset variable in the path (`"$S/wt-b"` with `$S` empty) becomes `/wt-b`.
Echo the variable first, and read `git worktree list` afterwards to see
where it landed.

**Already edited in the shared checkout?** Move the edits instead of
committing there, and only when every dirty path is yours:

```sh
git -C <repo> status --short     # anything not yours: stop and ask
git -C <repo> diff > <scratch>/x.patch   # `git add -N` new files first
git -C <worktree> apply <scratch>/x.patch
git -C <repo> stash push -m "<what>"     # then drop, once the worktree has them
```

**Check a commit without moving a branch:** `git worktree add --detach
<path> <sha>`.

**Git inside a hook** run from a worktree: use `git -C "$repo_root"`, not
`cd` plus a cleared `GIT_DIR`. An inherited `GIT_DIR` retargets git at
the wrong root (nixos-configs §44).

**Clean up** when the work has shipped or been abandoned:

```sh
scripts/worktree.py prune            # what it would remove; removes nothing
scripts/worktree.py prune --yes
```

It looks only at the `wt-*` worktrees `new` makes under its root, so a
subagent worktree the harness put there is left alone, and it removes
one only when it is clean and either landed on `origin/main` (by
patch-id, by a merged PR whose head commit is the branch's tip, or
detached with nothing ahead) or fresh (nothing ahead, never pushed). A
branch with nothing ahead is also kept until untouched for `--min-age`
minutes (default 60). It never touches the shared checkout, the
worktree it runs in, a locked one, or one on `main` or `master`.
Manual fallback:

```sh
git -C <repo> worktree remove <path>   # refuses a dirty one; check what's in it
git -C <repo> branch -d <branch>     # fails while a worktree holds it
```

Glance at `git worktree list` at session start; the session-start hook
prints it. Don't remove a worktree you don't recognize without checking
`git -C <path> status`. It may belong to a live session.

## See also

- `ship`: step 1 uses throwaway detached worktrees.
- Adapted from nixos-configs' `use-a-worktree` skill, and
  `scripts/worktree.py` from that repo's script of the same name.

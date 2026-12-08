---
name: handoff
description: Hands work to a fresh session by committing it to a branch and opening a PR whose body is the handoff note.
when_to_use: Asked for a handoff, to end or wrap up the session, or to continue in a fresh session.
---

# Handing work to a fresh session through a PR

## Applies to

The user asks for a handoff, says to wrap up or to continue in a new
session. That request is the user asking for a PR to be opened, which is
outward-facing; without it, don't open one. When a task has finished and
the next one is unrelated, offer a handoff instead of starting it.

A long session re-reads its whole history on every call, so a fresh
session that starts from a PR is cheaper than continuing. The PR holds
the state (branch, commits, CI, comments) and its body holds the
reasoning, so nothing has to be pasted between sessions.

Not for:

| ask | what to do |
|---|---|
| a summary of the session for the user to read | answer in chat |
| "ship it", "push", landing work | skill `ship`, which merges; a handoff opens the PR and stops |
| a design discussion with no file changes | file the note as an issue with the same body shape, under skill `propose-issue`'s rules (this repo only) |

## Steps

1. **Check where the work is.**

   ```sh
   git branch --show-current
   git status -sb
   git log --oneline origin/main..HEAD
   ```

   Work in the shared checkout moves to a worktree first (skill
   `use-a-worktree`). Never commit on `main`.
2. **Commit the work**, naming only the paths that belong to this task:
   `git commit -- <paths>`. If a dirty path is not yours, leave it and
   ask. Half-finished work is fine on a branch; say so in the body. Run
   `scripts/check` first: a red commit is named in **Open**, because
   `ship` won't land it (AGENTS.md, "Each commit is green on its own").
3. **Write the body to a file** in your scratch directory, under
   `.github/pull_request_template.md`'s headings, with the `🤖 Generated
   by an LLM agent` line at the top and the bottom:
   - **What changed**: one line per change.
   - **Why**: the goal, and each decision the user made with its reason,
     including rejected options, so the next session does not reopen
     them.
   - **Verified**: what was checked and the rung reached (AGENTS.md, "Say
     which rung you reached"). Say what was not checked.
   - **Deliberately left alone**: related things not touched, and why.
   - **Open**: questions waiting on the user and anything half done.
   - **Next**: the single next action, as a command or a file to open.
4. **Push and open the PR:**

   ```sh
   git push -u origin <branch>
   gh pr create --base main --body-file <body-file> --title "<type>: <summary>"
   ```

   To update the note later: `gh pr edit <n> --body-file <body-file>`.
5. **Give the user the start line** for the new session, with the PR
   number: `Continue PR #<n>: read it with gh pr view <n> --comments and
   gh pr diff <n>, then do its Next step.` Stop. Don't start the next
   task here, and don't merge.

## Rules

- Say "the user", never their name (AGENTS.md, Conventions).
- Public text says what a check enforces, not what got past it
  (AGENTS.md, "Public text"); a handoff body is public text.
- Name state by pointer (a PR, a branch, a path), not by copied value; a
  copied value goes stale (skill `fact-hygiene`).
- Leave out command output, file contents and the order things happened
  in. The next session can read the diff; it cannot recover a decision.
- Grep the body for `owner/repo#123` shapes before opening it; they ping
  another project.
- Keep the body under about forty lines apart from the headings.

## Picking it up

The new session reads the PR, not this session: `gh pr view <n>
--comments`, then `gh pr diff <n>`. It treats **Why** as settled unless
the user reopens it, and checks **Verified** against the diff before
relying on it. Continuing adds commits to the same branch, in a worktree
(`git worktree add <path> <branch>` after `git fetch origin`), and edits
the body when the state changes.

## See also

- `ship` (landing the PR a handoff opened), `use-a-worktree`,
  `.github/pull_request_template.md`.
- Adapted from nixos-configs' `handoff` skill.

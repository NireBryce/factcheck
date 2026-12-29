---
name: security-release
description: Suggests a release after a security fix, so that the repositories that pin factcheck can get it, and makes the release when the user agrees.
when_to_use: You fixed a security issue here, or a security fix landed and is not released yet, or the user asks for a security release or a point release.
---

# Releasing a security fix

## Applies to

Use this skill in the task in which you fixed a security issue in
factcheck, before you end it. Use it too when you see that a security
fix is on `experimental` and not in a release.

A security fix is a change that stops something harmful which the old
version allowed. Examples are text from a checked repository that
factcheck could run, a file outside the repository that a fixer could
write, a hook in `.agents/hooks/` that let through a command it has to
stop, and a GitHub action that a security advisory names.

It does not apply to the following cases:

| case | what to do |
|---|---|
| a bug without a security effect | It waits for the next release. |
| a leaked secret or token | Tell the user at once, because the secret has to be replaced. A release does not do that. |
| a release for another reason | See skill `ship`, "Promoting to `main`". |

## Why this exists

Consuming repositories pin factcheck to a revision, normally one on
`main`. A fix that has landed on `experimental` therefore protects none
of them until it is promoted. The session that made the fix knows that
it matters, and the next session does not. The user decides about a
release, because it is public and brings everything else on
`experimental` with it, so the user has to hear that there is something
to decide.

## Before you start

Land the fix first, with skill `ship`, in a PR that contains nothing
else. The fix can then be released or reverted by itself.

## Steps

1. List what a release would bring, and check that the fix is in the
   list:

   ```sh
   git fetch origin
   git log --oneline origin/main..origin/experimental
   ```

   If the fix is missing, it is on `main` already or it did not land.
   Find out which.

2. Suggest the release in your report, and ask one question. Say:

   - what factcheck enforces now, and that consuming repositories get it
     by moving their pin;
   - how urgent the release is, and why: whether the problem can happen
     in normal use;
   - the version. A security fix is a patch release, which raises only
     the last number, unless a consumer has to change its config or its
     plugins;
   - what else the list from step 1 has, and which rung each part
     reached (`AGENTS.md`, "Say which rung you reached").

   Wait for the answer. If it is no or later, say that the fix is on
   `experimental`, and stop.

3. After a yes, raise the version in `factcheck/__init__.py` and
   `pyproject.toml` with a PR to `experimental`. Then follow skill `ship`,
   "Promoting to `main`". It covers the promotion PR, the tag and the
   release notes, and says where it needs the user's yes again.

4. Tell the user which consuming repositories you know of and that each
   has to move its pin. Do not open a PR in one of them unless the user
   asks for that.

## What to write in public

Commit messages, PR bodies and release notes say what factcheck enforces
now and how that was verified (`AGENTS.md`, "Hard rules"). Don't describe
what got past the old version, because consuming repositories still run
it. Tell the user those details in the chat.

## If something fails

- **The other changes on `experimental` are not ready.** Say so. The user
  chooses between waiting and promoting everything, because `main` moves
  only through a promotion of `experimental`.
- **CI fails on the promotion PR.** Don't go around it because the fix is
  urgent. Tell the user what fails.
- **You are not sure that it is a security issue.** Say what you know, and
  let the user decide how urgent it is.

## See also

- `ship`: landing the fix, and the promotion.
- `investigate-bug`: finding the cause before you call something a
  security issue.
- `wiki/meta/skills-index.md`: which repository this was adapted from.

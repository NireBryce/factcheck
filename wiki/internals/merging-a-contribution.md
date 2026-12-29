# Merging a contribution

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page explains to a maintainer how to land a PR that somebody else
wrote, with fixes added, so that the contributor stays the author of their
commits. Skill `handling-contributions` has the steps and the commands.

## Contents

- [Who makes a change](#who-makes-a-change)
- [Which way of merging keeps the credit](#which-way-of-merging-keeps-the-credit)
- [Where your fixes go](#where-your-fixes-go)
- [What GitHub holds back](#what-github-holds-back)

## Who makes a change

Make a change yourself when you can, instead of requesting it. A request
costs the contributor time, and the PR waits for an answer. Request it when
only the contributor can make it.

An agent asks you who makes each change before it posts a review or a
comment (`AGENTS.md`, "Hard rules").

## Which way of merging keeps the credit

Use a merge commit, as for every PR in this repository. It leaves the
contributor's commits as they wrote them. The other ways change something:

- **Rebase and merge** writes each commit again with a new id. The author
  stays the same.
- **Squash and merge** makes one commit out of the contributor's commits
  and yours, so the history no longer shows who wrote which part.
- **Copying the change into a commit of your own** names you as the
  author, and the contributor's PR is closed without being merged.

## Where your fixes go

Your fixes go in separate commits on top of the contributor's, on the
branch of their PR. You can push there while "Allow edits from maintainers"
is on for the PR. PRs #186 and #190 landed this way: each has the
contributor's commits, then one from the maintainer.

If that setting is off, start your own branch at the contributor's last
commit, add your fixes and open a PR from it. GitHub's documentation says
that a PR is marked as merged when its commits reach the base branch in
another way, so the contributor's PR is marked too.

## What GitHub holds back

CI on a PR from a fork can wait for a maintainer's approval, because it
runs the contributor's code. Until then the PR shows no result from
`scripts/check`, and a green mark from another service says nothing about
the tests. Read the whole diff before you approve a run. After another
push, including your own, the new runs can wait again.

`scripts/ship.py ready` and `land` refuse a PR from a fork, so the skill
merges with `gh api` instead.

See also: [00-INDEX.md](00-INDEX.md) ·
[working-in-this-repo.md](working-in-this-repo.md)

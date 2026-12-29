# Contributing to factcheck

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

[Working in this repo](wiki/internals/working-in-this-repo.md) gives the
steps for setting up a clone, making a change, testing it and opening a PR.
You do not need a coding agent for any of them. PRs go to `experimental`,
and `scripts/check` runs what CI runs.

## A coding agent uses many tokens here

**Before you start an agent in this repository, know that its instructions
are about ten times as long as usual.** An agent reads `AGENTS.md` in every
session, before your first message, and sends it again with every request.
This costs money or usage limits, and leaves less of the context window for
the work.

This table compares the files, as of 2026-12-29:

| | here | elsewhere |
| --- | --- | --- |
| words in `AGENTS.md` | about 4,250 | median 335.5 for `AGENTS.md`, and 485 for `CLAUDE.md` |
| lines in `AGENTS.md` | about 450 | Claude Code's documentation recommends under 200 |

The medians are from
[a study of such files](https://arxiv.org/html/2511.12884v1) in public
repositories, and the words here are counted in the same way. The
recommendation is in
[Claude Code's documentation](https://code.claude.com/docs/en/memory).

These are the tokens that Claude Code uses for the files, as of 2026-12-29:

| what | tokens | when |
| --- | --- | --- |
| `AGENTS.md` | 8,400 | in every session |
| the descriptions of all skills | about 2,000 | in every session |
| the skills `use-a-worktree`, `review` and `ship` | about 9,500 together | in a session that lands a change |
| the full text of every skill | about 45,000 | only if a session uses all of them |

The first two rows are from the `/context` command. The other two are
estimates from the length of the files. Another agent or model counts
differently.

To use fewer tokens:

- Make a small change without an agent.
- Start a new session for each unrelated task, so that skills from the last
  one are not sent again.
- Run `/context` in Claude Code to see what a session holds.

This applies only to work on factcheck itself. Installing factcheck, or
running it on your own repository, loads none of these files into an agent.

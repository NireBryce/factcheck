# How this repository remembers things

_Last modified: 2026-12-28_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

An agent starts each session without a memory of earlier ones. This
repository keeps what they learned in files that git tracks. This page says
when an agent gets each kind of file, where to write something new, and
which rules a check enforces. These files replace the built-in memory of
the agent's program, which contributors turn off.

## Contents

- [Built-in memory stays off](#built-in-memory-stays-off)
- [When an agent gets each file](#when-an-agent-gets-each-file)
- [Where to write what you learned](#where-to-write-what-you-learned)
- [What is enforced](#what-is-enforced)
## Built-in memory stays off

Some programs keep a memory of their own. Claude Code has one, called auto
memory, which is on by default in local sessions. It writes notes under
`~/.claude/projects/`, outside the repository. Contributors turn it off here
for three reasons:

- Only one person has the notes, so other contributors repeat the same
  mistakes.
- Nobody reviews the notes, and factcheck does not read them.
- A note stays the same when the file that it describes changes, so an
  agent can get two answers that contradict each other.

In Claude Code, `"autoMemoryEnabled": false` turns it off, and so does the
environment variable `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. Both also turn off
the memory of subagents ([Claude Code's
documentation](https://code.claude.com/docs/en/memory), read 2026-12-28).
Put the setting in `.claude/settings.local.json` to change only your clone <!-- path-ok: each contributor creates this file, and git ignores it -->
of this repository.

As of 2026-12-28, `.agents/settings.json` does not have the setting, so each
contributor turns the memory off. [helen issue
79](https://github.com/NireBryce/helen/issues/79) tracks a trial of the
shared setting in helen, the repository that shares agent tooling between
projects, before it comes here.

If your agent already has notes about this repository, compare them with the
files here, and commit what is true and missing. The notes are then no
longer needed. An agent asks the user before it deletes them.

## When an agent gets each file

| When | What | What it holds |
|---|---|---|
| every session | `AGENTS.md`, and the name and description of each skill | rules for every change, and which skill fits which task |
| the start of a session, in Claude Code | the output of `.agents/hooks/session-start.sh` | the branch, the worktree and what is uncommitted |
| when it reads a file under `wiki/`, in Claude Code | `.agents/rules/wiki.md` | the rules for wiki pages |
| when a task matches a skill | `.agents/skills/<name>/SKILL.md` | one procedure in full |
| when it looks for it | [the lessons](lessons-learned.md) | past mistakes, grouped by the work that they apply to |
| when it looks for it | the wiki and the book | how factcheck works and how to use it |
| when it looks for it | issues, PRs and `git log` | open bugs, unfinished work, and the reasons for past changes |

No hook shows a lesson at the moment that it applies. Read the group for
your task in the lessons before you start.

## Where to write what you learned

| What you learned | Where it goes |
|---|---|
| a mistake that reached a commit, a consumer or CI | [the lessons](lessons-learned.md#add-a-lesson), and its rule in the file that people read while they do that work |
| a limit of a check that is accepted for now | [known limits](known-limits.md) |
| a bug that you do not fix now | an issue, by skill `propose-issue` |
| the state of work that another session continues | the body of a PR, by skill `handoff` |
| how factcheck works, a procedure, a rule or a term | the file that the table in [Edit the docs](working-in-this-repo.md#edit-the-docs) names |

The next session sees neither the chat nor notes on your computer.

## What is enforced

A rule reaches an agent in one of two ways:

1. **A check, a test or a hook stops the mistake.** `scripts/check` runs the
   tests and the checks, and CI runs the same script. In Claude Code,
   `.agents/hooks/git-guard-pretooluse.sh` stops some git commands before
   they run.
2. **The rule is only written down**, and works if an agent reads it.

Each lesson names what stops the mistake after `Enforced:`, or says `none`.

These checks keep the files themselves in order:

- `lessons-index` reports a lesson without "Seen", "Home" or "Enforced", and
  a Home that does not exist. `lesson-refs` reports a citation of a lesson
  that has no entry.
- `retells` reports a wiki section or the skill that it retells when one of
  them changed.
- `concepts` reports an entry whose term is no longer in the files that it
  names.
- `links`, `anchors` and `paths` report a reference to something that does
  not exist.

No check can tell whether a contributor turned the built-in memory off, or
whether a sentence is true.

See also: [working in this repo](working-in-this-repo.md) ·
[internals index](00-INDEX.md)

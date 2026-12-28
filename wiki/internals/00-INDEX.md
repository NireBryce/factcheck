# factcheck internals

_Last modified: 2026-12-28_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This folder holds pages for a contributor changing factcheck itself.
`AGENTS.md` at the repository root has the rules every change follows;
these pages say where things are in the code and give the steps for
common changes.

## Contents

- [Pages](#pages)

## Pages

- [working-in-this-repo.md](working-in-this-repo.md) gives a person the
  procedures for making a change, landing it, releasing, reporting a bug
  and editing the docs.
- [how-a-run-works.md](how-a-run-works.md) follows one
  `factcheck check` through the modules that run it.
- [adding-a-check.md](adding-a-check.md) gives the steps for adding a
  core check or a bundled plugin, from the module to its row in the book.
- [maintaining-the-book.md](maintaining-the-book.md) says where the
  book lives, what checks it, and how to build and change it.
- [developing.md](developing.md) lists the commands for working on
  factcheck, and what CI and the git hooks run.
- [design-notes.md](design-notes.md) records decisions made after a bug,
  and where factcheck came from.
- [lessons-learned.md](lessons-learned.md) lists past mistakes, the rule
  each one led to, and the file that holds the rule.
- [memory.md](memory.md) says where the repository keeps what agents learn,
  why contributors turn off the built-in memory of their agent, and which
  rules a check enforces.
- [known-limits.md](known-limits.md) lists limits in the checks that
  are accepted for now, with the fix considered and when to revisit it.

See also: [../00-INDEX.md](../00-INDEX.md)

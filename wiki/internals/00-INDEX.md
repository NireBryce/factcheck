# factcheck internals

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This folder holds pages for a contributor changing factcheck itself.
`AGENTS.md` at the repository root has the rules every change follows;
these pages say where things are in the code and give the steps for
common changes.

## Contents

- [Pages](#pages)

## Pages

- [how-a-run-works.md](how-a-run-works.md) follows one
  `factcheck check` through the modules that run it.
- [adding-a-check.md](adding-a-check.md) gives the steps for adding a
  core check or a bundled plugin, from the module to the README row.
- [maintaining-the-book.md](maintaining-the-book.md) says where the
  book lives, what checks it, and how to build and change it.
- [extraction.md](extraction.md) says how a check or a convention moves
  between factcheck and the repositories that use it, and how a move is
  verified.

See also: [../00-INDEX.md](../00-INDEX.md)

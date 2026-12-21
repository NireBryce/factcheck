# factcheck wiki

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This wiki holds the guides and notes that are too long for the README
or `AGENTS.md`: how to roll factcheck out and write plugins for it, how
its code is laid out, the wiki's own rules, its generated indexes, and
definitions of terms used across the repository. `README.md` at the
repository root is the user manual, `AGENTS.md` is the contributor guide
that agents load automatically, and the book under `book/` is a short
introduction with a walk-through. This wiki holds the detail all of them
point to.

## Contents

- [Start here by task](#start-here-by-task)
- [Pages](#pages)
- [Why links and not a rewrite](#why-links-and-not-a-rewrite)

## Start here by task

| Task | Read |
|---|---|
| Learn factcheck on a small example | the book's [walk-through](../book/src/walkthrough.md) |
| Turn factcheck on in an existing repository | [guides/rolling-out-factcheck.md](guides/rolling-out-factcheck.md) |
| Write a check for your own repository | [guides/writing-a-plugin.md](guides/writing-a-plugin.md) |
| Keep text that appears in several files the same | [guides/keeping-copies-in-step.md](guides/keeping-copies-in-step.md), then the book's [chapter](../book/src/keeping-copies-in-step.md) |
| Move a check between factcheck and a consumer | [internals/extraction.md](internals/extraction.md) |
| Find the code for a step of a run | [internals/how-a-run-works.md](internals/how-a-run-works.md) |
| Add a check to factcheck | [internals/adding-a-check.md](internals/adding-a-check.md) |
| Change or build the book | [internals/maintaining-the-book.md](internals/maintaining-the-book.md) |
| Add or edit a wiki page | [meta/styleguide-for-agents.md](meta/styleguide-for-agents.md), then skill `new-wiki-page` or `wiki-sync` |
| Find the skill for a task | [meta/skills-index.md](meta/skills-index.md) |
| Look up an unfamiliar term | [concepts/recent.md](concepts/recent.md), then [concepts/glossary.md](concepts/glossary.md) |
| See what changed in the wiki lately | [meta/recently-changed.md](meta/recently-changed.md), [meta/recently-created.md](meta/recently-created.md) |
| Move finished narrative off a page | skill `wiki-history-sweep` |
| Find a page that keeps needing hand edits | `wiki/meta/scripts/wiki_churn.py` |

## Pages

- [guides/](guides/00-INDEX.md) holds the guides for a maintainer who
  runs factcheck on their own repository: rolling it out, writing a
  plugin, and keeping copied text in step.
- [internals/](internals/00-INDEX.md) holds the pages for a contributor
  changing factcheck: how a run moves through the code, adding a check,
  maintaining the book, and moving checks in or out of factcheck.
- [meta/styleguide.md](meta/styleguide.md) and its condensed sibling
  [meta/styleguide-for-agents.md](meta/styleguide-for-agents.md) explain
  where a page goes, what every page must contain, the two-audiences
  rule, linking, and generated regions.
- [meta/skills-index.md](meta/skills-index.md) lists every skill with
  what it does and when to use it. It is generated from the skills'
  frontmatter.
- [meta/recently-changed.md](meta/recently-changed.md) and
    [meta/recently-created.md](meta/recently-created.md) are generated
  tables of the most recently changed and created pages.
- [concepts/recent.md](concepts/recent.md) and
    [concepts/glossary.md](concepts/glossary.md) define the repository's
  terms, conventions and mechanisms, each with the files that contain
  it.
- `wiki/meta/scripts/` holds the wiki's scripts. `recent_pages.py` and
  `concepts.py` produce the generated tables and support the concept
  checks; `history_candidates.py` and `wiki_churn.py` only print
  reports.

The lessons index that `AGENTS.md` refers to with "§N" is in the wiki
of nixos-configs, the repository factcheck was extracted from.

## Why links and not a rewrite

When a fact is written in two places, the two copies drift apart: one
gets updated and the other stays wrong. So a page here links to the
file that holds a fact (a module docstring, `AGENTS.md`, a skill)
instead of restating it. The style guide lists the exceptions. The one
intentional duplication, a page and its `<page>-for-agents.md` sibling,
is guarded by the `siblings` check, which fails when the two fall out of
step.

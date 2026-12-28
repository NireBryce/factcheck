# factcheck wiki

_Last modified: 2026-12-28_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This wiki holds the guides and notes that are too long for the book
or `AGENTS.md`: how to roll factcheck out and write plugins for it, how
its code is laid out, the wiki's own rules, its generated indexes, and
definitions of terms used across the repository. `README.md` at the
repository root is an overview, `AGENTS.md` is the contributor guide that
agents load automatically, and the book under `book/` is the user manual:
a walk-through, then a reference. This wiki holds the detail all of them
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
| Find passages that two docs both explain | [guides/finding-retold-passages.md](guides/finding-retold-passages.md) |
| Move a plugin of yours into factcheck | [guides/moving-a-plugin-into-factcheck.md](guides/moving-a-plugin-into-factcheck.md) |
| Make a change, open a PR, release, or fix a failing check | [internals/working-in-this-repo.md](internals/working-in-this-repo.md) |
| Find the code for a step of a run | [internals/how-a-run-works.md](internals/how-a-run-works.md) |
| Add a check to factcheck | [internals/adding-a-check.md](internals/adding-a-check.md) |
| See which mistakes were made before, and the rule each one led to | [internals/lessons-learned.md](internals/lessons-learned.md) |
| Find out where to write what you learned, and why an agent's built-in memory stays off | [internals/memory.md](internals/memory.md) |
| See which limits of a check are known, and when to revisit them | [internals/known-limits.md](internals/known-limits.md) |
| Maintain the wiki or the book: add or edit a page, find stale ones, or build the book | [meta/00-INDEX.md](meta/00-INDEX.md) |
| Find the agent skill for a task | [meta/skills-index.md](meta/skills-index.md) |
| Look up an unfamiliar term | [concepts/recent.md](concepts/recent.md), then [concepts/glossary.md](concepts/glossary.md) |
| See what changed in the wiki lately | [meta/recent-pages.md](meta/recent-pages.md) |

## Pages

- [guides/](guides/00-INDEX.md) holds the guides for a maintainer who
  runs factcheck on their own repository: rolling it out, writing a
  plugin, moving a plugin into factcheck, keeping copied text in step, and
  finding passages that two docs both explain.
- [internals/](internals/00-INDEX.md) holds the pages for a contributor
  changing factcheck: the procedures for working in the repository, how
  a run moves through the code, adding a check, and maintaining the book.
- [meta/](meta/00-INDEX.md) holds the wiki's own rules and indexes:
  the style guide, the index of agent skills, the recent-pages tables,
  the wiki's scripts, and the maintenance tasks for the wiki and the
  book.
- [concepts/recent.md](concepts/recent.md) and
  [concepts/glossary.md](concepts/glossary.md) define the repository's
  terms, conventions and mechanisms, each with the files that contain
  it.

## Why links and not a rewrite

When a fact is written in two places, the two copies drift apart: one
gets updated and the other stays wrong. So a page here links to the
file that holds a fact (a module docstring, `AGENTS.md`, a skill)
instead of restating it. The style guide lists the exceptions. The one
intentional duplication, a page and its `<page>-for-agents.md` sibling,
is guarded by the `siblings` check, which fails when the two fall out of
step.

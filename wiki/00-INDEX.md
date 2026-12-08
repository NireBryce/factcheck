# factcheck wiki

_Last modified: 2026-12-08_

This wiki holds notes about the repository that are too long for
`AGENTS.md` and don't belong in a skill: the wiki's own rules, its
generated indexes, and definitions of terms used across the repository.
`README.md` at the repository root is the user manual, and `AGENTS.md`
is the contributor guide that agents load automatically. This wiki holds
the detail both of them point to.

## Contents

- [Start here by task](#start-here-by-task)
- [Pages](#pages)
- [Why links and not a rewrite](#why-links-and-not-a-rewrite)

## Start here by task

| Task | Read |
|---|---|
| Add or edit a wiki page | [meta/styleguide-for-agents.md](meta/styleguide-for-agents.md), then skill `new-wiki-page` or `wiki-sync` |
| Find the skill for a task | [meta/skills-index.md](meta/skills-index.md) |
| Look up an unfamiliar term | [concepts/recent.md](concepts/recent.md), then [concepts/glossary.md](concepts/glossary.md) |
| See what changed in the wiki lately | [meta/recently-changed.md](meta/recently-changed.md), [meta/recently-created.md](meta/recently-created.md) |
| Move finished narrative off a page | skill `wiki-history-sweep` |
| Find a page that keeps needing hand edits | `wiki/meta/scripts/wiki_churn.py` |

## Pages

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

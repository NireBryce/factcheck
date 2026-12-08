# factcheck wiki

_Last modified: 2026-12-08_

Working notes about this repo that are too long for `AGENTS.md` and
don't belong in a skill: the wiki's own rules, its generated indexes and
the concepts a reader meets without a definition. `README.md` (at the
repo root) is the user-facing manual; `AGENTS.md` is the always-loaded
summary for agents; this wiki holds the detail both point to.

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
  [meta/styleguide-for-agents.md](meta/styleguide-for-agents.md): where a
  page goes, what every page carries, the two-audiences rule, linking and
  generated regions.
- [meta/skills-index.md](meta/skills-index.md): every skill with what it
  does and when to use it, generated from the skills' frontmatter.
- [meta/recently-changed.md](meta/recently-changed.md) and
  [meta/recently-created.md](meta/recently-created.md): generated tables
  of the newest pages.
- [concepts/recent.md](concepts/recent.md) and
  [concepts/glossary.md](concepts/glossary.md): the repo's terms,
  conventions and mechanisms, each with the file that carries it.
- `wiki/meta/scripts/`: the wiki's scripts. `recent_pages.py` and
  `concepts.py` back the generated tables and the concept checks;
  `history_candidates.py` and `wiki_churn.py` only report.

The past-mistakes index that `AGENTS.md` cites as "§N" lives in
nixos-configs' wiki, the repo factcheck was extracted from.

## Why links and not a rewrite

One fact written in two places drifts: the copy nobody edits stays
wrong. So a page here links to the file that holds a fact (a module
docstring, `AGENTS.md`, a skill) instead of restating it, and the
exceptions are named in the style guide. The one deliberate duplication,
a page and its `<page>-for-agents.md` sibling, has the `siblings` check under
it.

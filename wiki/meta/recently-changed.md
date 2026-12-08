# Recently changed pages

_Last modified: 2026-12-08_

This page lists the wiki pages whose content changed most recently,
newest first, ordered by each page's `_Last modified:` line. An edit
that doesn't update that line (a typo fix, a regenerated table) doesn't
move a page up the list. A `-for-agents` sibling isn't listed
separately, because its main page links to it. For pages that were
created recently, see [recently-created.md](recently-created.md).

## Contents

- [Pages](#pages)
- [How it stays current](#how-it-stays-current)

## Pages

<!-- generated:recently-changed -- from the `_Last modified:` line of each wiki page, newest 15, by `factcheck fix-generated`; change the source, not this table -->

| Page | Path | Last modified |
|---|---|---|
| [factcheck wiki](../00-INDEX.md) | `wiki/00-INDEX.md` | 2026-12-08 |
| [Concepts glossary](../concepts/glossary.md) | `wiki/concepts/glossary.md` | 2026-12-08 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-08 |
| [Skills index](skills-index.md) | `wiki/meta/skills-index.md` | 2026-12-08 |
| [Wiki style guide](styleguide.md) | `wiki/meta/styleguide.md` | 2026-12-08 |

<!-- /generated -->

## How it stays current

`wiki/meta/scripts/recent_pages.py` computes the rows and
`plugins/wiki_recent_regions.py` registers the region. `.githooks/pre-commit`
regenerates it when a commit stages a wiki page; without the hook, run
`python3 -m factcheck fix-generated wiki/meta/recently-changed.md`. The
`generated` check fails while it is out of date.

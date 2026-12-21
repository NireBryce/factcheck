# Recently changed pages

_Last modified: 2026-12-08_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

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
| [factcheck wiki](../00-INDEX.md) | `wiki/00-INDEX.md` | 2026-12-21 |
| [Concepts glossary](../concepts/glossary.md) | `wiki/concepts/glossary.md` | 2026-12-21 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-21 |
| [Guides for using factcheck](../guides/00-INDEX.md) | `wiki/guides/00-INDEX.md` | 2026-12-21 |
| [Keeping copies in step](../guides/keeping-copies-in-step.md) | `wiki/guides/keeping-copies-in-step.md` | 2026-12-21 |
| [Rolling out factcheck](../guides/rolling-out-factcheck.md) | `wiki/guides/rolling-out-factcheck.md` | 2026-12-21 |
| [Writing a plugin](../guides/writing-a-plugin.md) | `wiki/guides/writing-a-plugin.md` | 2026-12-21 |
| [factcheck internals](../internals/00-INDEX.md) | `wiki/internals/00-INDEX.md` | 2026-12-21 |
| [Adding a check to factcheck](../internals/adding-a-check.md) | `wiki/internals/adding-a-check.md` | 2026-12-21 |
| [Extraction: how checks and tooling move between repositories](../internals/extraction.md) | `wiki/internals/extraction.md` | 2026-12-21 |
| [How a run works in the code](../internals/how-a-run-works.md) | `wiki/internals/how-a-run-works.md` | 2026-12-21 |
| [Maintaining the book](../internals/maintaining-the-book.md) | `wiki/internals/maintaining-the-book.md` | 2026-12-21 |
| [Wiki style guide](styleguide.md) | `wiki/meta/styleguide.md` | 2026-12-21 |
| [Skills index](skills-index.md) | `wiki/meta/skills-index.md` | 2026-12-08 |

<!-- /generated -->

## How it stays current

`wiki/meta/scripts/recent_pages.py` computes the rows and
`plugins/wiki_recent_regions.py` registers the region. `.githooks/pre-commit`
regenerates it when a commit stages a wiki page; without the hook, run
`python3 -m factcheck fix-generated wiki/meta/recently-changed.md`. The
`generated` check fails while it is out of date.

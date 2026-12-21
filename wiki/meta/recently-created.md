# Recently created pages

_Last modified: 2026-12-08_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This page lists the wiki pages that were added most recently, newest
first, using dates taken from git history. Renames are followed, so a
moved page keeps the date it was first added. A page that has not been
committed yet counts as created today. A `-for-agents` sibling isn't
listed separately. Pages edited recently:
[recently-changed.md](recently-changed.md).

## Contents

- [Pages](#pages)
- [How it stays current](#how-it-stays-current)

## Pages

<!-- generated:recently-created -- from git history of wiki/, renames followed, newest 5; uncommitted pages count as today, by `factcheck fix-generated`; change the source, not this table -->

| Page | Path | Created |
|---|---|---|
| [Keeping copies in step](../guides/keeping-copies-in-step.md) | `wiki/guides/keeping-copies-in-step.md` | 2026-12-21 |
| [Extraction: how checks and tooling move between repositories](../internals/extraction.md) | `wiki/internals/extraction.md` | 2026-12-21 |
| [Guides for using factcheck](../guides/00-INDEX.md) | `wiki/guides/00-INDEX.md` | 2026-12-21 |
| [Rolling out factcheck](../guides/rolling-out-factcheck.md) | `wiki/guides/rolling-out-factcheck.md` | 2026-12-21 |
| [Writing a plugin](../guides/writing-a-plugin.md) | `wiki/guides/writing-a-plugin.md` | 2026-12-21 |

<!-- /generated -->

## How it stays current

This table is kept current the same way as the one in
[recently-changed.md](recently-changed.md#how-it-stays-current):
`wiki/meta/scripts/recent_pages.py` computes the rows, `.githooks/pre-commit`
regenerates the table, and the `generated` check fails while it is out
of date. A shallow clone has no history to read, and the check reports
that as a finding.

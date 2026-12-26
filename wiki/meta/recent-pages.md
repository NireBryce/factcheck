# Recent pages

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists the wiki pages added most recently and the pages whose
content changed most recently, newest first. A `-for-agents` sibling
isn't listed separately, because its main page links to it. For terms
and mechanisms introduced recently, see
[concepts/recent.md](../concepts/recent.md).

## Contents

- [Created](#created)
- [Changed](#changed)
- [How it stays current](#how-it-stays-current)

## Created

This table lists pages by the date they were first added under `wiki/`,
taken from git history. Renames are followed, so a moved page keeps the
date it was first added. A page that has not been committed yet counts
as created today.

<!-- generated:recently-created -- from git history of wiki/, renames followed, newest 5; uncommitted pages count as today, by `factcheck fix-generated`; change the source, not this table -->

| Page | Path | Created |
|---|---|---|
| [Lessons learned](../internals/lessons-learned.md) | `wiki/internals/lessons-learned.md` | 2026-12-24 |
| [Working in this repo](../internals/working-in-this-repo.md) | `wiki/internals/working-in-this-repo.md` | 2026-12-23 |
| [Design notes and provenance](../internals/design-notes.md) | `wiki/internals/design-notes.md` | 2026-12-22 |
| [Developing factcheck](../internals/developing.md) | `wiki/internals/developing.md` | 2026-12-22 |
| [Finding retold passages](../guides/finding-retold-passages.md) | `wiki/guides/finding-retold-passages.md` | 2026-12-22 |

<!-- /generated -->

## Changed

This table lists pages by their `_Last modified:` line. An edit that
doesn't update that line, such as a typo fix or a regenerated table,
doesn't move a page up the list.

<!-- generated:recently-changed -- from the `_Last modified:` line of each wiki page, newest 15, by `factcheck fix-generated`; change the source, not this table -->

| Page | Path | Last modified |
|---|---|---|
| [Concepts glossary](../concepts/glossary.md) | `wiki/concepts/glossary.md` | 2026-12-26 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-26 |
| [Lessons learned](../internals/lessons-learned.md) | `wiki/internals/lessons-learned.md` | 2026-12-26 |
| [Claude language examples](claude-language-examples.md) | `wiki/meta/claude-language-examples.md` | 2026-12-26 |
| [Rolling out factcheck](../guides/rolling-out-factcheck.md) | `wiki/guides/rolling-out-factcheck.md` | 2026-12-25 |
| [Developing factcheck](../internals/developing.md) | `wiki/internals/developing.md` | 2026-12-25 |
| [Maintaining the book](../internals/maintaining-the-book.md) | `wiki/internals/maintaining-the-book.md` | 2026-12-25 |
| [Working in this repo](../internals/working-in-this-repo.md) | `wiki/internals/working-in-this-repo.md` | 2026-12-25 |
| [factcheck wiki](../00-INDEX.md) | `wiki/00-INDEX.md` | 2026-12-24 |
| [factcheck internals](../internals/00-INDEX.md) | `wiki/internals/00-INDEX.md` | 2026-12-24 |
| [Adding a check to factcheck](../internals/adding-a-check.md) | `wiki/internals/adding-a-check.md` | 2026-12-24 |
| [Design notes and provenance](../internals/design-notes.md) | `wiki/internals/design-notes.md` | 2026-12-24 |
| [Finding retold passages](../guides/finding-retold-passages.md) | `wiki/guides/finding-retold-passages.md` | 2026-12-23 |
| [Keeping copies in step](../guides/keeping-copies-in-step.md) | `wiki/guides/keeping-copies-in-step.md` | 2026-12-23 |
| [How a run works in the code](../internals/how-a-run-works.md) | `wiki/internals/how-a-run-works.md` | 2026-12-23 |

<!-- /generated -->

## How it stays current

`wiki/meta/scripts/recent_pages.py` computes the rows of both tables,
and `plugins/wiki_recent_regions.py` registers them as generated
regions. `.githooks/pre-commit` regenerates this page when a commit
stages a wiki page; without the hook, run
`python3 -m factcheck fix-generated wiki/meta/recent-pages.md`. The
`generated` check fails while either table is out of date. The Created
table needs full git history, so a shallow clone makes the check report
a finding; CI checks out full history for this reason.

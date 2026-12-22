# Maintaining the wiki and the book

_Last modified: 2026-12-22_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This folder holds the wiki's own rules, indexes and scripts: what a page
must contain, which agent skill handles which task, which pages changed
lately, and the scripts that generate and report on the wiki. Use this
page when the task is keeping the wiki or the book in order, such as
adding a page, finding one that has gone stale, or building the book.
For pages about using or changing factcheck, start at the [wiki
index](../00-INDEX.md).

## Contents

- [Maintenance tasks](#maintenance-tasks)
- [Pages](#pages)

## Maintenance tasks

| Task | Read |
|---|---|
| Add or edit a wiki page | [styleguide-for-agents.md](styleguide-for-agents.md), then agent skill `new-wiki-page` or `wiki-sync` |
| Move finished narrative off a page | agent skill `wiki-history-sweep` |
| Find a page that keeps needing hand edits | `wiki/meta/scripts/wiki_churn.py` |
| Rewrite mannered or unclear prose | agent skill `plain-prose`, then [claude-language-examples.md](claude-language-examples.md) |
| Change or build the book | [../internals/maintaining-the-book.md](../internals/maintaining-the-book.md) |

## Pages

- [styleguide.md](styleguide.md) and its condensed sibling
  [styleguide-for-agents.md](styleguide-for-agents.md) explain where a
  page goes, what every page must contain, the two-audiences rule,
  linking, and generated regions.
- [skills-index.md](skills-index.md) lists every agent skill with what
  it does and when to use it. Its table is generated from the skills'
  frontmatter.
- [claude-language-examples.md](claude-language-examples.md) collects
  passages as an agent wrote them and as they read once rewritten
  plainly, each naming the habit it shows.
- [recent-pages.md](recent-pages.md) holds generated tables of the most
  recently created and changed pages.
- `wiki/meta/scripts/` holds the wiki's scripts. `recent_pages.py`
  computes the recent-pages tables. `concepts.py` holds the parser the
  `concepts` check uses, and its subcommands move old entries to the
  glossary (`rotate`), print the entries due for review (`brief`) and
  run the Haiku model passes (`review`, `suggest`); skill
  `wiki-concepts` explains each.
  `history_candidates.py` and `wiki_churn.py` only print reports.

See also: [../00-INDEX.md](../00-INDEX.md)

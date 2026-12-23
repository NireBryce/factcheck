# Wiki style guide

_Last modified: 2026-12-23_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page explains how pages in `wiki/` are laid out, named, linked and
kept up to date. Read it before adding a page, splitting one, or
reorganizing links. The rules follow from the "Why links and not a
rewrite" section of [../00-INDEX.md](../00-INDEX.md). For how to write
the prose itself, see the "Write plainly" rule in `AGENTS.md`, which
applies to every file in the repository, not only the wiki. This page
is adapted from nixos-configs' `wiki/meta/styleguide.md`, leaving out
that repository's topic folders.

> **Condensed version:**
> [styleguide-for-agents.md](styleguide-for-agents.md) covers the same
> rules without the explanations, for an agent that loads it in the
> middle of a task. Edit both pages in the same change.

## Contents

- [Where a page goes](#where-a-page-goes)
- [Naming](#naming)
- [Content shape](#content-shape)
- [Two audiences per page](#two-audiences-per-page)
- [Linking](#linking)
- [Keeping this from rotting](#keeping-this-from-rotting)
- [See also](#see-also)

## Where a page goes

- **The `wiki/` root** holds only the entry point, `00-INDEX.md`, and a
  `README.md` symlink to it. Every other page is in a folder.
- **`wiki/meta/`** holds the wiki's own rules and indexes: its
  `00-INDEX.md`, which lists the maintenance tasks for the wiki and the
  book, this page and its sibling, the skills index, the two
  recent-pages tables, and `scripts/`, which contains the wiki's
  generators and reports.
- **`wiki/concepts/`** holds the concept pages: `recent.md`, with the
  newest entries first and a length limit, and `glossary.md`, which
  receives entries as they move off `recent.md`. Skill `wiki-concepts`
  covers both.
- **A topic folder** (`wiki/<topic>/`) is added when two or more pages
  serve the same reader. Give it a `00-INDEX.md` and a `README.md`
  symlink, and link to it from the root index.
- **`<page>-for-agents.md`** is the condensed sibling of a long page:
  facts, paths, config keys, commands and pitfalls, one line each. The
  rule is in [Two audiences per page](#two-audiences-per-page).
- **`<page>-history.md`** is a companion for a page that has collected
  accounts of resolved problems (a replaced design, a bug that has been
  fixed) whose outcome still matters, but which readers don't need on
  every visit. Don't create one by default. The test is: does
  understanding the *current* behaviour need this paragraph, or only
  understanding how it came to be? Only paragraphs of the second kind
  move, and the original page keeps a summary of one or two sentences
  and a link. The procedure is skill `wiki-history-sweep`.
  `wiki/meta/scripts/history_candidates.py` lists sections that might
  qualify; most of what it lists does not, and it is designed to err
  that way.

## Naming

- Use kebab-case, matching the subject exactly.
- `00-INDEX.md` is reserved for a directory's index and is never used
  for a page about a single topic. The name sorts first in a directory
  listing.
- Every directory with a `00-INDEX.md` also has a `README.md` symlink to
  it, because that is the file GitHub displays by default. Edit the
  target, and never link to the symlink. factcheck's scopes skip
  symlinks, so the same content is not checked twice.
- Name a how-to page after the reader's task (adding a check), not after
  the module it touches. A plural noun suggests the page is a list of
  those things.

## Content shape

Every page starts like this:

```
# Page title

_Last modified: 2026-12-08_

<the LLM notice: the block from .agents/blocks/llm-notice.md>

<introduction: what this page is>

> **Condensed version:** ...   (only on a page with a sibling)

## Contents
```

- **`_Last modified: YYYY-MM-DD_`** comes directly after the title.
  Whoever changes a page's content updates it to today's date in the
  same change. A mechanical change (a regenerated table, a rewritten
  Contents block, a typo fix) does not update it. The date determines
  the order of the Changed table on [recent-pages.md](recent-pages.md),
  and it is what the `siblings` check compares. The `dates` check fails a page
  whose line is missing or not directly under the title, whose date is
  malformed or not a real date, or whose date is in the future. It
  cannot tell whether the date is still accurate; that is the editor's
  responsibility.
- **The LLM notice** comes next: the one-line `llm-notice` block from
  `.agents/blocks/llm-notice.md`. To add it, write the block's two
  markers with nothing between them and run
  `python3 -m factcheck fix-blocks <page>`, which fills in the text. It tells
  a reader that an LLM wrote the page before they rely on it; the
  README's longer notice says how the text is checked. The
  `required-blocks` check fails a page without it or with text above
  it, and the `blocks` check fails a copy that differs from the library
  file. Change the wording only in the library file, then run
  `python3 -m factcheck fix-blocks` on the pages that carry it.
- **`## Contents`** contains one link per `##` heading, placed after
  the introduction and the condensed-version pointer. Generate it with
  `python3 -m factcheck fix-contents <page>` rather than by hand:
  GitHub's heading slugs drop punctuation in ways that are easy to get
  wrong, and the fixer uses the same slug function as the `anchors`
  check. Pass only the page you changed. `<page>-for-agents.md` siblings
  and the concept pages have no Contents block; `<page>-history.md`
  companions do.
- **Link instead of restating.** Link to the file that holds a fact (a
  module docstring, `AGENTS.md`, a skill) rather than copying the fact
  in. When a page starts collecting explanations of *why* rather than
  pointers to *where*, the explanation belongs in the header of the
  linked file. The exceptions are this page, which is the source of the
  rules it states, and the concept pages, whose entries are definitions
  by design.
- **Write dates in full** (`2026-12-08`), never "today" or "last week",
  so a reader can tell from the page itself that it may be out of date.
- **See-also sections** point sideways to sibling pages and outward to
  the skill that describes the general form of a pitfall. The wiki page
  describes one instance; the skill holds the reusable lesson.

## Two audiences per page

A page of **1,000 words or more** (counted as `wc -w` counts them)
provides a condensed version for agents in
one of two ways: a `<page>-for-agents.md` sibling, or a `## Quick facts`
section as its first section after Contents.

**A sibling** suits a page whose main content is a long explanation,
where the condensed version is a small fraction of it. The main page
stays written for someone reading it with no background. The sibling
covers the same ground as compactly as possible, for an agent that
loaded it to do one thing and pays for every word of explanation around
that thing.

**Quick facts** suits a page that is already compact or procedural,
such as a runbook or a reference table. A sibling would repeat that
page, and every edit would have to be made twice. Put the condensed
facts at the top and leave the rest of the page as it is. Merge an
existing pair into this form when the sibling grows past about 45% of
its source's length, or when the two halves usually change in the same
commits. The 45% is a judgment call that no check enforces; the
`siblings` check's REVIEW finding starts at 50%.

**A sibling contains** paths, config keys, exact commands, check
names, and each pitfall as a single statement. Use tables where they
fit. A sibling may use short fragments: the complete-sentence rule in
`AGENTS.md` ("Write plainly") does not apply to it. **A sibling leaves out** how something came about, what was tried first,
who confirmed it, the reasoning behind a choice, and long see-also
lists. Include one see-also line pointing back to the main page.

**One thing that looks like narrative is not:** a qualifier on a
claim, such as `unverified` or `last checked <date>`. Who verified
something is narrative, but whether it was verified is part of the
fact. A sibling that drops the qualifier presents a guess as settled.
See skill `fact-hygiene`.

A page under 1,000 words may have a sibling but usually shouldn't: the
sibling's own title, date line and back-link cost more than the
compression saves. `<page>-history.md` companions and the glossary never
need one.

### The one deliberate duplication

A pair of pages states the same facts twice, which goes against "link
instead of restating". It is allowed because the `siblings` check
guards it. The check fails when:

- a sibling has no source page, or a page over the length threshold has
  neither a sibling nor a first-section `## Quick facts`;
- **the sibling's `_Last modified:_` date is earlier than its source's**.
  This means editing a page without updating its sibling fails the run
  and names the pair, which is the main purpose of the check;
- either page does not mention the other's filename (the check looks
  for the name, not for a markdown link).

It also reports a sibling that is more than half the length of its
source, as a REVIEW finding only. Cut explanation rather than facts; if
everything left is needed, being over the limit is acceptable.

If a change to the source page needs no change to the sibling (a
reordering, a typo fix), add a line like this to the sibling, directly
under its `_Last modified:_` line, to clear the date finding:

```
_Sibling reviewed: 2026-12-08 -- header reorder, no facts moved_
```

The reason is required, and a date in the future is itself a finding.
Never update the sibling's own date instead: that turns an omission the
check would catch into one nobody sees, and no check can tell the
difference.

## Linking

- Use relative paths, computed for the file's actual depth in the tree.
  Moving a page means checking every link in it.
- Link in both directions: an index links down to a page, and the page
  links back up.
- `links` fails a link to a file that doesn't exist, `anchors` fails a
  `#fragment` that matches no heading, and `paths` reports a backticked
  path that names no tracked file.

## Keeping this from rotting

The change that makes a page out of date also corrects it, rather than
leaving it for a follow-up (skill `wiki-sync`). Read an undated claim as
a statement about when someone last looked, not about the current state
of the code.

### Generated regions

A table made entirely of facts the repository already knows is not
written by hand. It sits between two comment lines:

```
<!-- generated:<name> -- from <source>, by `factcheck fix-generated`; ... -->
| ...the table... |
<!-- /generated -->
```

`python3 -m factcheck fix-generated <page>` rewrites everything between
the markers, the start marker's note included, from the generator
registered under the region's name, and the
`generated` check fails while a region is out of date. To change a
generated fact, change its source and regenerate; an edit made inside
the region is overwritten the next time it is regenerated. Regenerating
counts as a mechanical change: don't update the date or edit the
sibling for it.

The regions in this wiki come from plugins in `plugins/`, loaded through
`.agents/factcheck`: `wiki_skills_index.py` (the skills index) and
`wiki_recent_regions.py` (the two recent-pages tables). The recent-pages
tables go out of date whenever a page's date changes or a page is
added, so `.githooks/pre-commit` regenerates them and adds them to the
commit whenever a commit includes a wiki page.

### Sections that retell a skill

A wiki section may give a person the procedure that a skill gives an
agent. A `retells` marker under its heading names the skill section and
records a digest of both. The `retells` check (`plugins/retells.py`)
fails when either side changes, until someone compares them and runs
`python3 -m factcheck fix-retells <page>`. See skill `wiki-sync`. Link to
the skill instead when a person can follow it as it is.

### Concepts

A term, convention or mechanism that readers meet without a definition
gets an entry on [../concepts/recent.md](../concepts/recent.md) in the
change that introduces it. Each entry names the files that contain the
concept and an anchor, a piece of literal text that must still appear
in one of those files. The `concepts` check (`plugins/wiki_concepts.py`)
therefore fails when the concept is renamed or removed and the entry is
not updated. See skill `wiki-concepts`.

## See also

- [styleguide-for-agents.md](styleguide-for-agents.md), the condensed
  sibling.
- [../00-INDEX.md](../00-INDEX.md), the wiki's index.
- Skills `new-wiki-page`, `wiki-sync`, `wiki-concepts`,
  `wiki-history-sweep`, `trim-docs`.

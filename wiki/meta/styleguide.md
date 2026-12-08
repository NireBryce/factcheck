# Wiki style guide

_Last modified: 2026-12-08_

How pages in `wiki/` are laid out, named, linked and kept current. Read it
before adding a page, splitting one, or reorganizing links. The rules
come from [../00-INDEX.md](../00-INDEX.md)'s "Why links and not a
rewrite" paragraph. How to write the prose itself is `AGENTS.md`'s "Write
plainly" rule, which covers every file in the repo, not only the wiki.
Adapted from nixos-configs' `wiki/meta/styleguide.md`, with that repo's
topic folders left out.

> **Condensed version:**
> [styleguide-for-agents.md](styleguide-for-agents.md): the same ground
> with the narrative stripped out, for an agent loading it mid-task. Edit
> both pages in the same change.

## Contents

- [Where a page goes](#where-a-page-goes)
- [Naming](#naming)
- [Content shape](#content-shape)
- [Two audiences per page](#two-audiences-per-page)
- [Linking](#linking)
- [Keeping this from rotting](#keeping-this-from-rotting)
- [See also](#see-also)

## Where a page goes

- **`wiki/` root** holds only the entry point, `00-INDEX.md`, with a
  `README.md` symlink to it. Everything else is in a folder.
- **`wiki/meta/`** holds the wiki's own rules and indexes: this page and
  its sibling, the skills index, the two recent-pages tables, and
  `scripts/`, the wiki's generators and reports.
- **`wiki/concepts/`** holds the concept pages: `recent.md`, newest
  first and capped in length, and `glossary.md`, which takes what ages
  off `recent.md`. Skill `wiki-concepts` covers both.
- **A topic folder** (`wiki/<topic>/`) is added when two or more pages
  share a reader. Give it a `00-INDEX.md` and a `README.md` symlink, and
  link it from the root index.
- **`<page>-for-agents.md`** is the condensed sibling of a long page:
  facts, paths, config keys, commands and traps, one line each. The rule
  is in [Two audiences per page](#two-audiences-per-page).
- **`<page>-history.md`** is a companion for a page that has collected
  resolved incidents (a superseded design, a bug since fixed) whose
  outcome still matters but whose account doesn't need loading on every
  read. Don't reach for it by default. The test: does understanding the
  *current* behaviour need this paragraph, or only understanding how it
  came to be? Only the second kind moves, and the page keeps a one-to-two
  sentence summary and a link. Procedure: skill `wiki-history-sweep`;
  `wiki/meta/scripts/history_candidates.py` lists sections that might
  qualify, and most of its hits are wrong by design.

## Naming

- kebab-case, matching the subject exactly.
- `00-INDEX.md` is reserved for a directory's index, never a
  single-topic page. It sorts first in a listing.
- Each directory with a `00-INDEX.md` also carries a `README.md` symlink
  to it, the name GitHub shows by default. Edit the target; never link to
  the symlink. factcheck's scopes skip symlinks, so the same bytes aren't
  scanned twice.
- Name a how-to page for the reader's task (adding a check), not for
  the module it touches. A plural noun reads as a list of the things.

## Content shape

Every page opens like this:

```
# Page title

_Last modified: 2026-12-08_

<intro prose: what this page is>

> **Condensed version:** ...   (only on a page with a sibling)

## Contents
```

- **`_Last modified: YYYY-MM-DD_`** right after the title. Whoever changes
  a page's content bumps it to today in the same change; a mechanical
  touch (a regenerated table, a Contents rewrite, a typo) doesn't. The
  line orders [recently-changed.md](recently-changed.md) and is what the
  `siblings` check compares. The `dates` check fails a page without it, or
  with a malformed or future date; it can't tell whether the date is
  still true, which is on the editor.
- **`## Contents`**: one link per `##` heading, after the intro and the
  condensed-version pointer. Write it with
  `python3 -m factcheck fix-contents <page>`, never by hand: GitHub's
  heading slugs drop punctuation in ways that are easy to get wrong, and
  the fixer uses the same slug function the `anchors` check does. Pass
  only the page you changed. `<page>-for-agents.md` siblings and the concept
  pages carry no Contents block; `<page>-history.md` companions do.
- **Index over restatement.** Link to the file that holds a fact (a
  module docstring, `AGENTS.md`, a skill) rather than copying it in. When
  a page starts collecting *why* instead of *where*, the reasoning
  belongs in the linked file's own header. The exceptions: this page,
  which has nothing to link to, and the concept pages, whose entries are
  definitions by design.
- **Dates are absolute** (`2026-12-08`), never "today" or "last week", so
  a stale page can be recognized from its own text.
- **See-also sections** point sideways to sibling pages and outward to
  the skill that carries the general form of a trap. The wiki page is the
  instance; the skill is the reusable lesson.

## Two audiences per page

A page over **1,000 words** serves an agent one of two ways: a
`<page>-for-agents.md` sibling, or a `## Quick facts` section as its first
section after Contents.

**A sibling** is for a page whose human half is long narrative, where the
dense version is a fraction of it. The human page stays explanation for
someone reading cold; the sibling is the same ground at maximum density,
for an agent that loaded it to do one thing and pays for every token of
narrative around that thing.

**Quick facts** is for a page that is already compact or procedural: a
runbook, a reference table. There a sibling would restate the page and
every edit would be paid twice. Put the dense facts at the top and leave
the body as written. Fold an existing pair into this shape when the
sibling passes about 45% of its source's words, or when the two halves
change in the same commits most of the time.

**What goes in a sibling**: paths, config keys, exact commands, check
names, and each trap as one declarative line. Tables where a table fits.
**What doesn't**: how something came to be, what was tried first, who
confirmed it, the reasoning behind a choice, see-also sprawl. One
see-also line back to the human page.

**One thing that looks like narration and isn't**: a qualifier on a
claim, such as `unverified` or `last checked <date>`. Who verified
something is narration; whether it was verified is part of the fact, and
a sibling that drops it states a guess as settled. Skill `fact-hygiene`.

A page under 1,000 words may have a sibling but usually shouldn't: the
sibling's own title, date line and back-link outweigh what compressing it
saves. `<page>-history.md` companions and the glossary never need one.

### The one deliberate duplication

A pair states the same facts twice, against "index over restatement". It
is allowed because `siblings` guards it. The check fails when:

- a sibling has no source page, or a page over the line has neither a
  sibling nor a first-section `## Quick facts`;
- **the sibling's `_Last modified:_` predates its source's**, so editing a
  page without following in its sibling fails the run and names the
  pair. This is the point of the check;
- the two pages don't link to each other.

It also reports a sibling over half its source's word count, as REVIEW
only: cut narration, not facts, and if what's left is all load-bearing,
over budget is the right answer.

A source edit with nothing to sync (a reorder, a typo) clears the
staleness finding with a line on the sibling:

```
_Sibling reviewed: 2026-12-08 -- header reorder, no facts moved_
```

The reason is mandatory and a future date is itself a finding. Never bump
the sibling's own date instead: that turns a caught omission into a
silent one, and no check can tell the difference.

## Linking

- Relative paths, recomputed for the file's actual depth. Moving a page
  means walking every link in it.
- Link both ways: an index links down to a page, and the page links back
  up.
- `links` fails a link to a file that doesn't exist, `anchors` a
  `#fragment` that names no heading, and `paths` reports a backticked
  path that names no tracked file.

## Keeping this from rotting

Whichever change makes a page stale corrects it in the same change, not
as a follow-up (skill `wiki-sync`). Read an undated claim as a claim
about when someone last looked, not about the tree today.

### Generated regions

A table whose every fact the repo already knows is not written by hand.
It sits between two comment lines:

```
<!-- generated:<name> -- from <source>, by `factcheck fix-generated`; ... -->
| ...the table... |
<!-- /generated -->
```

`python3 -m factcheck fix-generated <page>` rewrites everything between
them from the source the marker names, and the `generated` check fails
while a region is out of date. To change a generated fact, change its
source and regenerate; an edit inside the region is undone on the next
run. A regeneration is a mechanical touch: no date bump, no sibling edit.

The regions here come from plugins in `plugins/`, loaded through
`.agents/factcheck`: `wiki_skills_index.py` (the skills index) and
`wiki_recent_regions.py` (the two recent-pages tables). The recent-pages
tables go stale whenever a page's date changes or a page is added, so
`.githooks/pre-commit` regenerates and stages them when a commit stages a
wiki page.

### Concepts

A term, convention or mechanism that a reader meets without a definition
gets an entry on [../concepts/recent.md](../concepts/recent.md) in the
change that introduces it. Each entry names the files that carry the
concept and a literal anchor text that must still be in one of them, so
the `concepts` check (`plugins/wiki_concepts.py`) fails when the concept
is renamed or removed and the entry isn't. Skill `wiki-concepts`.

## See also

- [styleguide-for-agents.md](styleguide-for-agents.md), the condensed
  sibling.
- [../00-INDEX.md](../00-INDEX.md), the wiki's index.
- Skills `new-wiki-page`, `wiki-sync`, `wiki-concepts`,
  `wiki-history-sweep`, `trim-docs`.

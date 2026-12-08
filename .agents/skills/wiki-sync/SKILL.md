---
name: wiki-sync
description: Checks whether your change left a wiki page stale, and fixes it in the same change.
when_to_use: At the end of any change that could make something the wiki states no longer true.
---

# Keeping the wiki in sync

## Applies to

The end of any change that could make something `wiki/` states no longer
true. The rule (`wiki/meta/styleguide.md`, "Keeping this from rotting"):
the change that makes a page stale corrects it, not a follow-up. Skip it
when the change touches nothing the wiki describes. Grep first instead of
opening every page.

## Triggers

- Moving or renaming a file a wiki page links to or names in backticks.
- Changing a fact a page states as current: a check name, a config key,
  a command, a path, a script's behaviour.
- Adding, renaming or removing a skill: the skills index regenerates from
  frontmatter (below), but a page naming the skill in prose doesn't.
- Introducing a term, convention or mechanism a reader will meet without
  a definition: an entry on `wiki/concepts/recent.md` (skill
  `wiki-concepts`). Renaming or removing one that has an entry: the
  `concepts` check fails until the entry follows.

**Don't hand-edit generated regions.** A table between
`<!-- generated:<name> ... -->` and `<!-- /generated -->` is rewritten
from its source by `python3 -m factcheck fix-generated <page>`. Change the
source the marker names, then run it. Only columns the marker calls
hand-written are yours to edit. Don't bump the date for a regeneration.

**Bumping a page's `_Last modified:` line, or adding, moving or deleting
a page, makes the recent-pages tables stale.** `.githooks/pre-commit`
regenerates them when a commit stages a wiki page. Without the hook, run
`python3 -m factcheck fix-generated wiki/meta/recently-changed.md wiki/meta/recently-created.md`
before committing; `scripts/check` fails until you do.

## Procedure

1. **Name what changed as facts, not files** ("check X now reads key Y",
   "path A moved to B"). Search for the fact, not the commit description.
2. **Find candidate pages**: `grep -rln "<old-name-or-path-or-fact>" wiki/`.
3. **Read each page against the new state, not memory.** Re-derive it
   from the file itself.
4. **Edit stale pages in the same change**
   (`wiki/meta/styleguide-for-agents.md`): absolute dates, relative links
   recomputed for the file's depth, and a reason that grows into an
   argument goes in the linked file's header instead. **Bump
   `_Last modified:`** on every page you edited, not on pages you only
   read. `dates` catches a missing or malformed line, never a stale date.
5. **Edit the `-for-agents` sibling of every page you touched, in the
   same change.** The sibling is the copy an agent reads. `siblings`
   fails when its date predates its source's. **Don't satisfy it by
   bumping the sibling's date**: edit it, then bump. If the source edit
   has nothing to sync (a reorder, a typo), add
   `_Sibling reviewed: YYYY-MM-DD -- <reason>_` under the sibling's date
   line. A page opening with `## Quick facts` has no sibling: update that
   section in place.
6. **If nothing in `wiki/` mentions what changed, say so and stop.** Don't
   manufacture an edit.

## See also

`wiki/meta/styleguide.md` and its `-for-agents` sibling; skills
`new-wiki-page`, `wiki-concepts`, `docs-audit`. Adapted from
nixos-configs' `wiki-sync` skill.

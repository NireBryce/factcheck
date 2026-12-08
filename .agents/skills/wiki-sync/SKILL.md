---
name: wiki-sync
description: Checks whether your change left a wiki page stale, and fixes it in the same change.
when_to_use: At the end of any change that could make something the wiki states no longer true.
---

# Keeping the wiki in sync

## Applies to

Use this skill at the end of any change that could make something
stated in `wiki/` no longer true. The rule (`wiki/meta/styleguide.md`, "Keeping this from
rotting") is that the change which makes a page out of date also
corrects it; it is not left for a follow-up. Skip this when the change
touches nothing the wiki describes. Search first rather than opening
every page.

## When it is needed

- You moved or renamed a file that a wiki page links to or names in
  backticks.
- You changed something a page states as current: a check name, a
  config key, a command, a path, or a script's behaviour.
- You added, renamed or removed a skill. The skills index is regenerated
  from the skills' frontmatter (see below), but a page that names the
  skill in prose is not.
- You introduced a term, convention or mechanism that readers will meet
  without a definition. Add an entry to `wiki/concepts/recent.md` (skill
  `wiki-concepts`). If you renamed or removed something that already has
  an entry, the `concepts` check fails until the entry is updated.

**Don't edit generated regions by hand.** A table between
`<!-- generated:<name> ... -->` and `<!-- /generated -->` is rewritten
from its source by `python3 -m factcheck fix-generated <page>`. Change
the source named in the marker, then run that command. Only columns the
marker describes as hand-written are yours to edit. Regenerating a
table does not count as a content change, so don't update the page's
date for it.

**Updating a page's `_Last modified:` line, or adding, moving or
deleting a page, makes the recent-pages tables out of date.**
`.githooks/pre-commit` regenerates them when a commit includes a wiki
page. If the hooks are not enabled, run
`python3 -m factcheck fix-generated wiki/meta/recently-changed.md wiki/meta/recently-created.md`
before committing; `scripts/check` fails until you do.

## Procedure

1. **Describe what changed as facts, not as files** ("check X now reads
   key Y", "path A moved to B"). Search for the fact, not for the
   wording of your commit message.
2. **Find pages that might mention it**:
   `grep -rln "<old-name-or-path-or-fact>" wiki/`.
3. **Read each page against the current state of the code**, not
   against your memory of it. Check each fact in the file itself.
4. **Edit pages that are out of date, in the same change**
   (`wiki/meta/styleguide-for-agents.md`). Use full dates, recompute
   relative links for the file's depth in the tree, and if an
   explanation grows into an argument, move it to the header of the file
   it links to. **Update `_Last modified:`** on every page you edited,
   but not on pages you only read. The `dates` check catches a missing
   or malformed date line, but cannot tell whether the date is correct.
5. **For every page you changed that has a `-for-agents` sibling, edit
   the sibling in the same change.** The sibling is the version agents
   read. The `siblings` check fails when a sibling's date is earlier than
   its source page's date. **Don't fix that by only updating the
   sibling's date**: edit the content, then update the date. If the
   change to the source needs nothing in the sibling (a reordering, a
   typo fix), add `_Sibling reviewed: YYYY-MM-DD -- <reason>_` under the
   sibling's date line. A page that opens with `## Quick facts` has no
   sibling; update that section in place instead.
6. **If nothing in `wiki/` mentions what changed, say so and stop.**
   Don't make an edit just to have made one.

## See also

`wiki/meta/styleguide.md` and its `-for-agents` sibling; skills
`new-wiki-page`, `wiki-concepts`, `docs-audit`. Adapted from
nixos-configs' `wiki-sync` skill.

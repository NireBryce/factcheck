---
name: wiki-sync
description: Checks whether your change left a wiki page stale, or a skill and the wiki section that retells it out of step, and fixes it in the same change.
when_to_use: At the end of any change that could make something the wiki states no longer true, after editing a skill, or when the self-check reports STALE RETELLING.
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
- You edited a skill, or a wiki section that retells one (see "Skills and
  the wiki sections that retell them").
- You added, renamed or removed a skill. The skills index is regenerated
  from the skills' frontmatter (see below), but a page that names the
  skill in prose is not.
- You introduced a term, convention or mechanism that readers will meet
  without a definition. Add an entry to `wiki/concepts/recent.md` (skill
  `wiki-concepts`). If you renamed or removed something that already has
  an entry, the `concepts` check fails until the entry is updated.

**If you moved files or directories**, use `git mv`, then run
`python3 -m factcheck fix-refs dry-run` to list the references it would
rewrite, and `python3 -m factcheck fix-refs apply` to rewrite them. Read
every `REVIEW` line it prints. Those mark code that builds a moved path
from pieces or counts directories up, which no link check sees. Then run
`scripts/check`.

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
`python3 -m factcheck fix-generated wiki/meta/recent-pages.md`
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
   sibling's date line. A reviewed date at or after the source's date
   clears the finding. The reason is required, and a date in the future
   is itself a finding, so the claim can be audited in the diff. A page
   that opens with `## Quick facts` has no sibling; update that section
   in place instead.

   Two cases need care:

   - **History goes on the main page only.** How something came about
     and who verified it stay out of the sibling, which carries the
     conclusion. The date bump on the main page still trips `siblings`,
     so add `_Sibling reviewed:_` once you have confirmed the sibling
     needs no edit. Keep any qualifier on a claim ("unverified", "last
     checked `<date>`"), because it states how confident the claim is
     (skill `fact-hygiene`).
   - **A sibling that restates its page almost word for word**, or a pair
     that changes in the same commits, should become a `## Quick facts`
     page (`wiki/meta/styleguide.md`). Do that in a separate change.
6. **If nothing in `wiki/` mentions what changed, say so and stop.**
   Don't make an edit just to have made one.

## Skills and the wiki sections that retell them

A skill gives an agent a procedure, and a wiki section may give a person
the same one in other words. A marker under the section's heading links
the two:

```md
<!-- retells: ship#promoting-to-main skill=1a2b3c4d here=5e6f7a8b -->
```

It names the skill and the slug of the skill's heading, and holds a digest
of each side. The `retells` check (`plugins/retells.py`) reports STALE
RETELLING when either side has changed since the two were compared.

1. Read both sections. Ask of each step, command and condition on one
   side whether the other still agrees. The wording may differ, and the
   wiki section may leave out what only an agent needs.
2. Make the matching edit in the skill or the wiki section, whichever is
   now wrong. If the change needs nothing on the other side, leave it.
3. Record the comparison with `python3 -m factcheck fix-retells <page>`.
   **Don't run it without comparing**: it records digests, and cannot
   tell whether anyone read the text.

When you write a wiki section that retells a skill, add a marker without
the digests, then follow the same steps. Prefer a link to the skill when
the reader can follow the skill as it is.

## If something fails

- `retells` reports STALE RETELLING: compare the two sections, as in
  "Skills and the wiki sections that retell them". For BROKEN RETELLING,
  the skill or its heading was renamed: correct the marker.
- `siblings` fails: edit the sibling, then update its date. Don't update
  the date alone (step 5).
- `generated` names a stale region: run
  `python3 -m factcheck fix-generated <page>`. Don't edit the table by
  hand.
- The recent-pages tables are stale after a date change or a page move:
  run `python3 -m factcheck fix-generated wiki/meta/recent-pages.md`.
- Nothing in `wiki/` mentions what changed: say so and stop (step 6).

## See also

`wiki/meta/styleguide.md` and its `-for-agents` sibling; skills
`new-wiki-page`, `wiki-concepts`, `docs-audit`. Adapted from
nixos-configs' `wiki-sync` skill.

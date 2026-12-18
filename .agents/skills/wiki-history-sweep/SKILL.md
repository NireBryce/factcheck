---
name: wiki-history-sweep
description: Moves a wiki page's resolved-incident narrative into a history companion page, and finds the pages that need it.
when_to_use: A wiki page carries narrative about fully resolved problems, or running the history candidates sweep.
---

# Moving resolved history into a `<page>-history.md` companion

## Applies to

A page in `wiki/` contains an account of something that is **fully
resolved**, such as a fixed bug, a replaced design, a retired check, or
a completed checklist item. The outcome still matters, but reading the
account no longer helps anyone use the current system. Use this skill
for a planned cleanup, or when such a section gets in the way of an
edit.

| situation | what to do |
|---|---|
| the page is just wordy | `trim-docs` (tightens text in place, moves nothing) |
| facts on the page are out of date | `wiki-sync` |
| a section explains current behaviour, however old it is | leave it (see the test below) |

## The test (apply it conservatively)

From `wiki/meta/styleguide.md`, "Where a page goes":

> Does understanding the **current** behaviour need this paragraph, or
> only understanding how it came to be?

**Only paragraphs of the second kind move.** Current behaviour is often
explained through the story of how a problem was found, so a section
about current behaviour can read like history. A section that says what
to change if something else changes, or that describes a bug still open
upstream, stays where it is.

**A section's reason for staying can expire.** A section kept because
it explained a setting becomes history once that setting is removed. The
candidate script only scores words and cannot detect this; you have to
read the current code.

## Before you start

- Do the work in a worktree (`use-a-worktree`).

## Steps

1. **Find candidates:**
   ```sh
   wiki/meta/scripts/history_candidates.py            # everything scoring above 0
   wiki/meta/scripts/history_candidates.py --min 6    # only stronger matches
   wiki/meta/scripts/history_candidates.py --page wiki/<page>.md
   ```
   The output is a ranked report and changes nothing. Most of its
   matches are wrong, so treat it as a reading list. The script's
   docstring explains what each marker means.
2. **Read each candidate and apply the test.** If you can name the
   current behaviour a section explains, it stays.
3. **Move the section** to `<page>-history.md` next to the page. Create
   that file with skill `new-wiki-page`'s skeleton; it keeps a Contents
   block and never gets a sibling.
4. **Leave a summary of one or two sentences, plus a link**, on the
   original page. A bare link with no summary is not enough.
5. **Update `_Last modified:` on both pages.** Update the original
   page's `-for-agents` sibling in the same change, or the `siblings`
   check fails (`wiki-sync` step 5).
6. **Run `python3 -m factcheck fix-contents <page>`** on each page whose
   headings changed, then run `scripts/check`, then run the candidate
   script again on the page to confirm the moved section no longer
   scores.

## Common mistakes

- Don't run `fix-contents` on pages you did not change: it adds Contents
  blocks to pages that are exempt from having one.
- Don't assume the two exemption lists match. A `<page>-history.md` needs no
  sibling but does keep `## Contents`, so `[siblings] exempt` and
  `[contents] exempt` in `.agents/factcheck` differ on purpose.

## If something fails

- The Contents block no longer matches after you removed a heading: run
  `python3 -m factcheck fix-contents <page>`. Don't edit it by hand.
- A history companion page lost its Contents block: `scripts/check`
  reports MISSING CONTENTS for a page with headings and no block.
  Restore it with `fix-contents` on that page.
- Contents blocks appeared on pages that should have none: `fix-contents`
  was run on more than the pages you changed. Revert the others.

## See also

`wiki/meta/styleguide.md`; `wiki/meta/scripts/history_candidates.py`;
skills `wiki-sync`, `trim-docs`. Adapted from nixos-configs'
`wiki-history-sweep` skill.

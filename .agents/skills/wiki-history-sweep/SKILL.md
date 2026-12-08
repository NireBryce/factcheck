---
name: wiki-history-sweep
description: Moves a wiki page's resolved-incident narrative into a history companion page, and finds the pages that need it.
when_to_use: A wiki page carries narrative about fully resolved problems, or running the history candidates sweep.
---

# Sweeping resolved narrative into a `<page>-history.md` companion

## Applies to

A `wiki/` page holds narrative about something **fully resolved** (a
fixed bug, a superseded design, a retired check, a done checklist item)
whose outcome matters but whose account no longer informs current use.
Use it for a deliberate sweep or when such a section is in the way of an
edit.

| ask | do |
|---|---|
| wiki page just wordy | `trim-docs` (tightens in place, moves nothing) |
| facts went stale | `wiki-sync` |
| section *about* a live behaviour, however old | leave it (test below) |

## The test (conservative)

From `wiki/meta/styleguide.md`, "Where a page goes":

> Does understanding the **current** behaviour need this paragraph, or
> only understanding how it came to be?

**Only the second kind moves.** A live mechanism is often explained
through the story of how it was found, so a live section can read like
history. A section that states a fix to apply if something changes, or
describes a bug that is still open upstream, stays.

**A section's justification can expire.** A section kept because it
explained a live setting becomes history when that setting is removed.
The script scores words and can't see this; only reading the current
code does.

## Steps

1. **Find candidates:**
   ```sh
   wiki/meta/scripts/history_candidates.py            # everything scoring > 0
   wiki/meta/scripts/history_candidates.py --min 6    # stronger hits only
   wiki/meta/scripts/history_candidates.py --page wiki/<page>.md
   ```
   The output is ranked and report-only. Most hits are wrong; treat it
   as a reading list. Marker meanings are in the script's docstring.
2. **Apply the test by reading each hit.** If you can name the current
   behaviour the section explains, it stays.
3. **Move it** to `<page>-history.md` beside the page (create it with
   skill `new-wiki-page`'s skeleton; it keeps a Contents block and never
   gets a sibling).
4. **Leave a 1-2 sentence summary plus a link** on the original page,
   never a bare pointer.
5. **Bump `_Last modified:` on both pages.** Update the `-for-agents`
   sibling in the same change or `siblings` fails (`wiki-sync` step 5).
6. **Run `python3 -m factcheck fix-contents <page>`** on each page whose
   headings changed, then `scripts/check`, then rerun the script on the
   swept page to confirm the section stopped scoring.

## Traps

- Run `fix-contents` only on pages you changed: it adds blocks to exempt
  pages.
- A `<page>-history.md` needs no sibling but does keep `## Contents`. The two
  exemption lists in `.agents/factcheck` (`[siblings] exempt`,
  `[contents] exempt`) are different on purpose.

## See also

`wiki/meta/styleguide.md`; `wiki/meta/scripts/history_candidates.py`;
skills `wiki-sync`, `trim-docs`. Adapted from nixos-configs'
`wiki-history-sweep` skill.

---
paths:
  - "wiki/**"
---

# Editing wiki pages

Start at `wiki/00-INDEX.md`, which routes by task. A change that may have
made a page stale: skill `wiki-sync`. A new page: skill `new-wiki-page`.
The rules are `wiki/meta/styleguide-for-agents.md`.

## Every page

`# Title`, then `_Last modified: YYYY-MM-DD_` (bump it when you change
content), intro prose, then `## Contents` written by
`python3 -m factcheck fix-contents <page>`, never by hand. `dates` and
`contents` in `scripts/check` fail a page without them.
`<page>-for-agents.md` siblings and the concept pages carry no Contents block.

## Long pages: a pair or a Quick facts section

A page over 1,000 words has one of two shapes:

- **A pair.** `<page>.md` is explanation for a human reading cold.
  `<page>-for-agents.md` covers the same ground at maximum density:
  paths, config keys, commands, every trap as one line, no narrative.
  Read the `<page>-for-agents.md` half.
- **One page opening with `## Quick facts`**, for compact or procedural
  pages where a sibling would only restate the page. Read that section
  first.

`siblings` fails when a sibling's `_Last modified:_` predates its
source's. Edit the sibling in the same change. Don't bump its date to
satisfy the check: that hides the omission. If the edit has nothing to
sync (a reorder, a typo), add a dated `_Sibling reviewed: YYYY-MM-DD --
<reason>_` line to the sibling.

## Generated regions

A table between `<!-- generated:<name> ... -->` and `<!-- /generated -->`
is rewritten from its source by `python3 -m factcheck fix-generated
<page>`. Change the source the marker names, never the table. Bumping a
page's date or adding a page makes `wiki/meta/recently-changed.md` and
`recently-created.md` stale; `.githooks/pre-commit` regenerates them when
a wiki page is staged.

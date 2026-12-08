---
name: new-wiki-page
description: Creates a wiki page with the date line, Contents block, sibling decision and index entry the self-check requires.
when_to_use: Creating any new page under wiki, such as a topic page, a how-to or a new index.
---

# Creating a new wiki page

## Applies to

Creating any page under `wiki/`. Not for fixing facts on an existing page
(`wiki-sync`), tightening prose (`trim-docs`), moving resolved narrative
out (`wiki-history-sweep`), or writing a skill (`new-skill`).

## Steps

1. **Name and place it** (`wiki/meta/styleguide-for-agents.md`, "Where a
   page goes"). kebab-case; `00-INDEX.md` is only for a directory's index.
   A new folder gets its own `00-INDEX.md`, a `README.md` symlink to it
   (`ln -s 00-INDEX.md README.md`) and a link from `wiki/00-INDEX.md`.
2. **Skeleton**: `# Title`, then `_Last modified: YYYY-MM-DD_` (today,
   absolute), intro prose, then `## Contents` from
   `python3 -m factcheck fix-contents <page>`, never by hand. Pass only
   the page you created.
3. **Sibling decision.** Under about 1,000 words: no sibling. Over it: a
   `<page>-for-agents.md` sibling for long narrative, or `## Quick facts` as
   the first section for a compact or procedural page
   (`wiki/meta/styleguide.md`, "Two audiences per page"). Each half of a
   pair links to the other and carries its own date line; the sibling
   has no Contents block.
4. **Link it in the same change**: a row in `wiki/00-INDEX.md`'s task
   table or Pages list (or its folder's index), and a pointer from any
   page whose prose it takes over. An unlinked page is never found.
5. **New term?** If the page introduces a term a reader will meet
   elsewhere without a definition, add an entry to
   `wiki/concepts/recent.md` (skill `wiki-concepts`).
6. **Regenerate the recent-pages tables**:
   `python3 -m factcheck fix-generated wiki/meta/recently-changed.md wiki/meta/recently-created.md`.
   `.githooks/pre-commit` does this at commit time when the hooks are
   wired; running it now keeps `scripts/check` clean before then.
7. **Run `scripts/check`.** It covers dates, Contents, pairs, links,
   anchors, paths, generated regions and concepts.

## Traps

- Don't run `fix-contents` across every page: it adds blocks to
  `<page>-for-agents.md` siblings and concept pages, which are exempt.
- An empty sibling made "for later" makes `siblings` watch a page with
  nothing in it. Add the sibling when the page crosses the line.

## See also

`wiki/meta/styleguide.md` and its `-for-agents` sibling; skills
`wiki-sync`, `wiki-concepts`, `trim-docs`. Adapted from nixos-configs'
`new-wiki-page` skill.

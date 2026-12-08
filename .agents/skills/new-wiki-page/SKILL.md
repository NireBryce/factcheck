---
name: new-wiki-page
description: Creates a wiki page with the date line, Contents block, sibling decision and index entry the self-check requires.
when_to_use: Creating any new page under wiki, such as a topic page, a how-to or a new index.
---

# Creating a new wiki page

## Applies to

Use this skill when creating any page under `wiki/`. For other wiki tasks use a different
skill: `wiki-sync` to correct facts on an existing page, `trim-docs` to
tighten prose, `wiki-history-sweep` to move resolved history off a
page, and `new-skill` to write a skill.

## Steps

1. **Choose the name and location**
   (`wiki/meta/styleguide-for-agents.md`, "Where a page goes"). Use
   kebab-case. The name `00-INDEX.md` is reserved for a directory's
   index. A new folder needs its own `00-INDEX.md`, a `README.md`
   symlink to it (`ln -s 00-INDEX.md README.md`), and a link from
   `wiki/00-INDEX.md`.
2. **Write the skeleton.** Start with `# Title`, then
   `_Last modified: YYYY-MM-DD_` with today's date written out in full,
   then a short introduction, then `## Contents`. Generate the Contents block with
   `python3 -m factcheck fix-contents <page>` rather than writing it by
   hand, and pass only the page you created.
3. **Decide whether the page needs a condensed version.** A page under
   about 1,000 words does not. A longer page needs either a
   `<page>-for-agents.md` sibling (for long explanatory pages) or a
   `## Quick facts` section as its first section (for compact or
   procedural pages); see `wiki/meta/styleguide.md`, "Two audiences per
   page". Each page of a pair links to the other and has its own date
   line; the sibling has no Contents block.
4. **Link to the page in the same change**: add a row to
   `wiki/00-INDEX.md`'s task table or its Pages list (or the folder's
   own index), and add a pointer from any page whose content the new
   page takes over. A page that nothing links to will not be found.
5. **If the page introduces a term** that readers will meet elsewhere
   without a definition, add an entry to `wiki/concepts/recent.md`
   (skill `wiki-concepts`).
6. **Regenerate the recent-pages tables**:
   `python3 -m factcheck fix-generated wiki/meta/recently-changed.md wiki/meta/recently-created.md`.
   If the git hooks are enabled, `.githooks/pre-commit` does this when
   you commit; running it now keeps `scripts/check` passing in the
   meantime.
7. **Run `scripts/check`.** It checks dates, Contents blocks, page
   pairs, links, anchors, paths, generated regions and concept entries.

## Common mistakes

- Don't run `fix-contents` on every page. It adds Contents blocks to
  `<page>-for-agents.md` siblings and concept pages, which are supposed
  to have none.
- Don't create an empty sibling to fill in later. The `siblings` check then
  tracks a page with nothing in it. Add the sibling once the page is
  long enough to need it.

## See also

`wiki/meta/styleguide.md` and its `-for-agents` sibling; skills
`wiki-sync`, `wiki-concepts`, `trim-docs`. Adapted from nixos-configs'
`new-wiki-page` skill.

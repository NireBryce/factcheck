# Keeping copies in step

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page helps choose among factcheck's four ways of keeping text in
several places consistent: three keep copies identical, and pins keep
a reference to a region valid. It also covers what the book does not:
writing a generated region, blocks in code files, and the mistakes each
mechanism invites. The book's chapter
[Keeping copies in step](../../book/src/keeping-copies-in-step.md) runs
a block library, a mirror and a pin on a small repository; read it
first. The README's [Pins](../../README.md#pins) and
[Marked blocks and mirrors](../../README.md#marked-blocks-and-mirrors)
sections list every setting.

## Contents

- [Quick facts](#quick-facts)
- [Choosing a mechanism](#choosing-a-mechanism)
- [Working with a block library](#working-with-a-block-library)
- [Writing a generated region](#writing-a-generated-region)
- [Blocks in code files](#blocks-in-code-files)
- [Mistakes the checks report](#mistakes-the-checks-report)
- [How this repository uses them](#how-this-repository-uses-them)
## Quick facts

- Many copies of one passage: block library (`[blocks] dir`, check
  `blocks`, fixer `fix-blocks <files>`).
- One original region and one copy: mirror (`[[mirrors]]`, check
  `mirrors`, fixer `fix-mirrors <id|all>`).
- Text derived from the repository: generated region (a plugin calls
  `genregions.register`; check `generated`, fixer
  `fix-generated <pages>`).
- A region something outside the docs refers to: pin (`[[pins]]`,
  check `pins`, tools `pin-gen`, `pin-show`).
- A required copy on every page of a scope needs a check of its own; this
  repository's is `plugins/required_blocks.py`.
- `restatement` skips marked blocks and generated regions, because the
  checks above own them.
- The `blocks` check only reads, and nothing runs `fix-blocks` for you.
  A stale copy fails `factcheck check` until you run it.
- `fix-blocks` rewrites the lines between the markers and keeps the
  markers. Two empty markers are enough to add a library block to a page.

## Choosing a mechanism

| You have | Use | Edit | Then run |
|---|---|---|---|
| a passage repeated in many files | block library | the library file | `factcheck fix-blocks <files>` |
| a passage with one natural home and one copy | mirror | the source region | `factcheck fix-mirrors <id>` |
| text derived from the repository, such as a list of files | generated region | the source the plugin reads | `factcheck fix-generated <pages>` |
| a region a test or script refers to | pin | nothing; fix the pin when it breaks | `factcheck pin-show` |

A block library and a mirror both compare marked blocks, and they differ
in where the original lives. A library file holds no markers and appears
on no page, so every page carries an equal copy. A mirror's source is a
region of a real page, which suits a passage written for that page and
quoted once elsewhere. When a mirrored passage gains a third copy, move
it to the library; each mirror compares one pair, so three copies take
two mirrors pointing at the same source.

## Working with a block library

The `blocks` check compares each copy with its library file and never
writes. `fix-blocks` is the only command that changes a copy, and
nothing in factcheck, its git hooks or CI runs it for you. It replaces
the lines between `<!-- block:NAME -->` and `<!-- /block:NAME -->` and
leaves the markers, including any note on the opening marker, as they
were.

- **To add a block to a page**, write the two markers with nothing
  between them and run `python3 -m factcheck fix-blocks <page>`. It
  fills in the library text with a blank line on each side. For example,
  these two lines give a new wiki page the LLM notice:

  ```md
  <!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->
  <!-- /block:llm-notice -->
  ```

- **To change a block's text**, edit the library file, then rewrite
  every page that carries it. `fix-blocks` leaves a page whose copy
  already matches untouched, so it is safe to pass it every page that
  mentions the block:

  ```sh
  git grep -l 'block:llm-notice' -- '*.md' | xargs python3 -m factcheck fix-blocks
  ```

  It prints an `updated` line for each page it rewrote. Each
  `BLOCK DRIFT` finding from `scripts/check` also names a stale page,
  with the `fix-blocks` command for it.
- **To add a new library block**, put its text in a new file under the
  library directory (`.agents/blocks/` here). The block's name is the
  filename without its extension. Until a page marks it, the check
  reports an `UNUSED BLOCK` REVIEW finding.

## Writing a generated region

A generated region is rendered by a plugin from facts it reads in the
repository, so the copy has no hand-written original. The book chapter
[Generating a table](../../book/src/generating-a-table.md) writes such a
plugin, a table of the scripts under `scripts/` with a hand-written
description column, and shows each finding the `generated` check and
the `fix-generated` fixer print. The chapter does not
cover these points:

- **Use the key cell's text as the row id.** A hand cell is carried over
  when the old row's key cell equals the row id, or contains it as a
  whole word of letters, digits, `_` and `-`. A row id such as
  `build.sh` does not match `` `scripts/build.sh` ``, so every <!-- path-ok: example names from the book chapter's plugin -->
  regeneration drops that row's description; `fix-generated` prints a
  `dropped` line for each.
- `factcheck.genregions` is used by this repository's plugins and by
  consumers', but `AGENTS.md` does not list it among the public API
  modules, so its signatures may change without notice.
  `Block`, in the same module, renders a region that is not a table.

## Blocks in code files

A marked block works in any text file. In code, the marker follows the
language's comment leader: `# block:name` and `# /block:name` in
Python, shell or TOML, `// block:name` in C. In markdown only the
`<!--` form counts, because `# block:name` there is a heading.

- Add code files to the `blocks` scope (`[scopes] blocks`); its
  default holds markdown only.
- The library text is copied as written, so a library file for a block
  in code must carry the comment leader on every line.
- A file that is not UTF-8 is still checked, but `fix-blocks` does not
  rewrite it.

## Mistakes the checks report

- **A block name used twice in one file.** Names are unique per file;
  the second start marker is an `AMBIGUOUS BLOCK` finding.
- **A heading selector in a mirror.** A heading or `start`/`end`
  selector includes its boundary lines, so the source's heading must
  match the target's too. Use `block` on both sides.
- **A library file no page marks.** The `blocks` check reports an
  `UNUSED BLOCK` REVIEW finding; delete the file or mark the passage.
- **A pin whose selector matches two places.** It resolves to nothing,
  not to the first match, and `pins` reports it.
- **A copy edited in place.** The next fixer run overwrites it. Edit the
  library file, the mirror's source or the generated region's source.

## How this repository uses them

- The one-line LLM notice at the top of every wiki page and book
  chapter is the library block `.agents/blocks/llm-notice.md`; the
  README carries the full notice, `.agents/blocks/llm-notice-full.md`.
  `plugins/required_blocks.py` fails a page that lacks its notice.
- The README's checks tables, the wiki's skills index and its
  recent-pages tables are generated regions, rendered by the plugins
  under `plugins/`.
- nixos-configs keeps its `AGENTS.md` "Write plainly" section and a copy
  in its wiki's writing style guide in step with a mirror.

See also: [writing a plugin](writing-a-plugin.md) ·
[guides index](00-INDEX.md)

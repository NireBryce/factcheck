# Keeping copies in step

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page helps choose among factcheck's four ways of keeping text in
several places consistent: three keep copies identical, and pins keep
a reference to a region valid. It also covers what the book leaves
out: details of generated regions that the book's chapter on them skips,
blocks in code files, and the mistakes each mechanism invites. The book's chapter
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
- The `blocks` check compares only copies that exist; it does not require
  a page to have one. To require a block on every page of a scope, use a
  plugin check, such as this repository's `plugins/required_blocks.py`,
  copied into your repository and listed under `[plugins] load`.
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
| a region a test or script refers to | pin | nothing; fix the pin when it breaks | `factcheck check` (`pin-show` prints where each pin resolves) |

A block library and a mirror both compare marked blocks, and they differ
in where the original lives. A library file holds no markers and appears
on no page, so every page carries an equal copy. A mirror's source is a
region of a real page, which suits a passage written for that page and
quoted once elsewhere. Each mirror compares one pair, so a third copy
needs a second mirror with the same source. Once a passage has more than
one copy, a library file is usually simpler: move the passage there.

## Working with a block library

The `blocks` check compares each copy with its library file and never
writes. `fix-blocks` is the only command that changes a copy, and
nothing in factcheck, its git hooks or CI runs it for you. It replaces
the lines between `<!-- block:NAME -->` and `<!-- /block:NAME -->` and
leaves the markers, including any note on the opening marker, as they
were.

- **To add a block to a page**, write the two markers with nothing
  between them and run `factcheck fix-blocks <page>`. It fills in the
  library text, with a blank line on each side in a markdown file. For
  example,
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
  git grep -l 'block:llm-notice' -- '*.md' | xargs factcheck fix-blocks
  ```

  It prints an `updated` line for each page it rewrote. Each
  `BLOCK DRIFT` finding from `factcheck check` also names a stale page,
  with the `fix-blocks` command for it.
- **To add a new library block**, put its text in a new file under the
  library directory (`.agents/blocks/` here). The block's name is the
  filename without its extension. Until a page marks it, the check
  reports an `UNUSED BLOCK` REVIEW finding.
- **Whitespace and names.** Blank lines at a block's edges and trailing
  whitespace are ignored when comparing. A block name may use letters,
  digits, `_`, `.` and `-`; two library files with the same name and
  different extensions are a `BAD BLOCKS` finding.

## Writing a generated region

A generated region is rendered by a plugin from facts it reads in the
repository, so there is no original text to edit: change the facts or
the plugin, then run `fix-generated`. The book chapter
[Generating a table](../../book/src/generating-a-table.md) writes such a
plugin, a table of the scripts under `scripts/` with a hand-written
description column, and shows each finding the `generated` check and
the `fix-generated` fixer print. The chapter does not
cover these points:

- **Use the key cell's text as the row id.** A hand cell is carried over
  when the old row's key cell equals the row id, or contains it as a
  whole token of letters, digits, `_`, `-` and `.`. The id `build.sh` <!-- path-ok: example names from the book chapter's plugin -->
  matches the cell `scripts/build.sh`, with or without backticks, <!-- path-ok: example names from the book chapter's plugin -->
  because `/` and backticks split the cell into tokens and a token's
  final dot is dropped. An id that is not a whole token of the old key
  cell does not match. A row whose old cells find no match loses its hand-written
  text; `fix-generated` prints a `dropped` line for each.
- **Keep the region's page in the `pages` scope.** The `generated` check
  reads only that scope. `fix-generated` writes any page you name, but
  for a page outside the scope, `factcheck check` reports
  `MISSING REGION`.
- `factcheck.genregions` is used by this repository's plugins and by
  consumers', but `AGENTS.md` does not list it among the public API
  modules, so its signatures may change without notice.
  `Block`, in the same module, renders a region that is not a table.

## Blocks in code files

A marked block works in any text file. In code, the marker follows the
language's comment leader: `# block:name` and `# /block:name` in
Python, shell or TOML, `// block:name` in C. In markdown only the
`<!--` form counts, because `# block:name` there is a heading.

- Add code files to the `blocks` scope (`[scopes] blocks`). Setting it
  replaces the default, `**/*.md`, so list the markdown globs too, for
  example `blocks = ["**/*.md", "scripts/**/*.py"]`.
- In a code file, `fix-blocks` and `fix-mirrors` add no blank lines
  around the text they fill in.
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
- **A pin whose selector matches two places.** The `pins` check reports
  `AMBIGUOUS PIN` instead of using the first match. For a heading, add
  `level`; for `start` or `end`, choose text that appears once.
- **A region no loaded plugin registered.** `UNKNOWN REGION` means no
  plugin in `[plugins] load` registered that name; check the list and
  the spelling.
- **A `|` in a hand-written cell.** Write it as `\|`; an unescaped one
  adds a column, and the check reports `GEN ERROR`.
- **A start marker without its end.** The checks report `BROKEN BLOCK`
  for a block and `BROKEN REGION` for a generated region.
- **A copy edited in place.** The next fixer run overwrites it. Edit the
  library file, the mirror's source or the generated region's source.
  A generated region's hand-written cells are the exception: you edit
  them in the page, and the fixer keeps them.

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

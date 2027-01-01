# Keeping copies in step

_Last modified: 2026-12-31_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page helps choose among factcheck's four ways of keeping text in
several places consistent: three keep copies identical, and pins keep
a reference to a region valid. It also covers what the book leaves
out: details of generated regions that the book's chapter on them skips,
portals in code files, and the mistakes each mechanism invites. The book's chapter
[Keeping copies in step](../../book/src/keeping-copies-in-step.md) runs
a portal library, a mirror and a pin on a small repository; read it
first. The book's reference chapter
[Text portals, mirrors and pins](../../book/src/blocks-mirrors-pins.md) lists every
setting.

## Contents

- [Quick facts](#quick-facts)
- [Choosing a mechanism](#choosing-a-mechanism)
- [Working with a portal library](#working-with-a-portal-library)
- [Writing a generated region](#writing-a-generated-region)
- [Portals in code files](#portals-in-code-files)
- [Mistakes the checks report](#mistakes-the-checks-report)
- [How this repository uses them](#how-this-repository-uses-them)
## Quick facts

- Many copies of one passage: portal library (`[portals] dir`, check
  `portals`, fixer `fix-portals <files>`).
- One original region and one copy: mirror (`[[mirrors]]`, check
  `mirrors`, fixer `fix-mirrors <id|all>`).
- Text derived from the repository: generated region (a plugin calls
  `genregions.register`; check `generated`, fixer
  `fix-generated <pages>`).
- A region something outside the docs refers to: pin (`[[pins]]`,
  check `pins`, tools `pin-gen`, `pin-show`).
- The `portals` check compares only copies that exist; it does not require
  a page to have one. To require a portal on every page of a scope, use a
  plugin check, such as this repository's `plugins/required_portals.py`,
  copied into your repository and listed under `[plugins] load`.
- `restatement` skips text portals and generated regions, because the
  checks above own them.
- The `portals` check only reads, and nothing runs `fix-portals` for you.
  A stale copy fails `factcheck check` until you run it.
- `fix-portals` rewrites the lines between the markers and keeps the
  markers. Two empty markers are enough to add a portal to a page.

## Choosing a mechanism

| You have | Use | Edit | Then run |
|---|---|---|---|
| a passage repeated in many files | portal library | the library file | `factcheck fix-portals <files>` |
| a passage with one natural home and one copy | mirror | the source region | `factcheck fix-mirrors <id>` |
| text derived from the repository, such as a list of files | generated region | the source the plugin reads | `factcheck fix-generated <pages>` |
| a region a test or script refers to | pin | nothing; fix the pin when it breaks | `factcheck check` (`pin-show` prints where each pin resolves) |

A portal library and a mirror both compare text portals, and they differ
in where the original lives. A library file does not mark its own text
and appears on no page, so every page carries an equal copy. A mirror's source is a
region of a real page, which suits a passage written for that page and
quoted once elsewhere. Each mirror compares one pair, so a third copy
needs a second mirror with the same source. Once a passage has more than
one copy, a library file is usually simpler: move the passage there.

## Working with a portal library

The book's reference says how `portals` and `fix-portals` work, in
[Text portals and mirrors](../../book/src/blocks-mirrors-pins.md#text-portals-and-mirrors).
These points help when a library is in daily use:

- **To add a portal to a page**, write its two markers with nothing between
  them and run the fixer. These two lines give a new wiki page the LLM
  notice:

  ```md
  <!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->
  <!-- /block:llm-notice -->
  ```

  In a markdown file, the fixer leaves a blank line on each side of the
  text it fills in.

- **To change a portal's text**, edit the library file, then rewrite
  every page that carries it:

  ```sh
  git grep -l 'block:llm-notice' -- '*.md' | xargs factcheck fix-portals
  ```

  It prints an `updated` line for each page it rewrote. Each
  `PORTAL DRIFT` finding from `factcheck check` also names a stale page,
  with the `fix-portals` command for it.
- **To add a new portal**, put its text in a new file under the
  library directory (`.agents/blocks/` here). The portal's name is the
  filename without its extension. Until a page marks it, the check
  reports an `UNUSED PORTAL` REVIEW finding.
- **Whitespace and names.** Blank lines at a portal's edges and trailing
  whitespace are ignored when comparing. A portal name may use ASCII
  letters, digits, `_`, `.` and `-`, and each part between dots starts
  and ends with a letter, a digit or `_`; two library files with the same name and
  different extensions are a `BAD PORTALS` finding.

## Writing a generated region

A generated region is rendered by a plugin from facts it reads in the
repository, so there is no original text to edit: change the facts or
the plugin, then run `fix-generated`. The book chapter
[Generating a table](../../book/src/generating-a-table.md) writes such a
plugin, a table of the scripts under `scripts/` with a hand-written
description column, and shows the `GEN ERROR`,
`EMPTY HAND CELL` and `STALE GENERATED` findings; "Mistakes the checks
report" below covers others. The chapter does not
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
- **Declare the programs a region's row source runs with `needs`.** A region
  takes `needs=("gh",)` (factcheck.genregions.Region). The names a region can
  use are `gh` and `nix`; any other name counts as unavailable, so a
  misspelled one skips the region on every machine. Where a capability is
  unavailable, the region is skipped and the check reports `REGION NEEDS`, a
  REVIEW finding, so a machine without the program still checks everything
  else.
- `factcheck.genregions` is used by this repository's plugins and by
  consumers', but `AGENTS.md` does not list it among the public API
  modules, so its signatures may change without notice.
  `Block`, in the same module, renders a region that is not a table.

## Portals in code files

A text portal works in any text file. The book's
[Text portals and mirrors](../../book/src/blocks-mirrors-pins.md#text-portals-and-mirrors)
section
gives the marker syntax for each comment leader, and says that a
library file for a portal in code must carry the comment leader on
every line. Two more points apply to code files:

- Add code files to the `portals` scope (`[scopes] portals`). Setting it
  replaces the default, `**/*.md`, so list the markdown globs too, for
  example `portals = ["**/*.md", "scripts/**/*.py"]`.
- In a code file, `fix-portals` and `fix-mirrors` add no blank lines
  around the text they fill in.

## Mistakes the checks report

- **A portal name used twice in one file.** Names are unique per file;
  the second start marker is an `AMBIGUOUS PORTAL` finding.
- **A heading selector in a mirror.** A heading or `start`/`end`
  selector includes its boundary lines, so the source's heading must
  match the target's too. Use `portal` on both sides.
- **A library file no page marks.** The `portals` check reports an
  `UNUSED PORTAL` REVIEW finding; delete the file or mark the passage.
- **A pin whose selector matches two places.** The `pins` check reports
  `AMBIGUOUS PIN` instead of using the first match. For a heading, add
  `level`; for `start` or `end`, choose text that appears once.
- **A region no loaded plugin registered.** `UNKNOWN REGION` means no
  plugin in `[plugins] load` registered that name; check the list and
  the spelling.
- **A region's markers twice on one page.** The `generated` check
  reports `DUPLICATE REGION`. Delete one copy by hand, because
  `fix-generated` updates both and removes neither. If the table has
  hand-written columns, compare them first: each copy keeps its own cells.
- **A region whose program is missing.** `REGION NEEDS` is a REVIEW
  finding: the region declared a capability, such as `gh`, and that
  program is unavailable on this machine. The region is skipped and
  everything else is still checked; run factcheck where the program
  exists. `factcheck check` does not fail on it, but `fix-generated` leaves
  the region unchanged and exits 1.
- **A `|` in a hand-written cell.** Write it as `\|`; an unescaped one
  adds a column, and the check reports `GEN ERROR`.
- **A start marker without its end.** The checks report `BROKEN PORTAL`
  for a portal and `BROKEN REGION` for a generated region.
- **A copy edited in place.** The next fixer run overwrites it. Edit the
  library file, the mirror's source or the generated region's source.
  A generated region's hand-written cells are the exception: you edit
  them in the page, and the fixer keeps them.

## How this repository uses them

- The one-line LLM notice at the top of every wiki page and book
  chapter is the portal `.agents/blocks/llm-notice.md`; the
  README carries the full notice, `.agents/blocks/llm-notice-full.md`.
  `plugins/required_portals.py` fails a page that lacks its notice.
- The book's checks tables, the wiki's skills index and its
  recent-pages tables are generated regions, rendered by the plugins
  under `plugins/`.
- nixos-configs keeps its `AGENTS.md` "Write plainly" section and a copy
  in its wiki's writing style guide in step with a mirror.

See also: [writing a plugin](writing-a-plugin.md) ·
[guides index](00-INDEX.md)

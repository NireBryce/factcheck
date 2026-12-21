# Recently introduced concepts

_Last modified: 2026-12-21_

This page lists the terms, conventions and mechanisms this repository
introduced, newest first, so a reader who meets one without a definition can look it up.
The page stays under the wiki's 1,000-word threshold for long pages;
when it grows past that, `wiki/meta/scripts/concepts.py rotate` moves
the oldest entries to the [glossary](glossary.md). Skill `wiki-concepts`
describes the entry format, the checks, and the Haiku relevance pass.

_Last swept for new concepts: 2026-12-08_

## Entries

### Block library
_Introduced: 2026-12-20 · Checked: 2026-12-20_

A block library is a directory, named by `[blocks] dir`, in which each
file is one passage, named by its filename without the extension. A
document includes a passage by marking a block with that name, and the
`blocks` check fails when the marked text differs from the library file.

Where: `factcheck/checks/blocks.py`
Anchor: `LibraryError`

### Marked block
_Introduced: 2026-12-20 · Checked: 2026-12-20_

A marked block is a region of a file between two marker comments,
`<!-- block:name -->` and `<!-- /block:name -->` in markdown, or the same
words after `#`, `//` or another comment leader in code. A pin's `block`
selector resolves to it, and a mirror compares two of them, so a section
copied between files can be checked against its original.

Where: `factcheck/markers.py`, `factcheck/checks/mirrors.py`
Anchor: `MARKER`

### Bundled plugin
_Introduced: 2026-12-12 · Checked: 2026-12-12_

A bundled plugin is a check that ships with factcheck but runs only in a
repository whose config lists it under `[plugins] bundled`. Checks that
enforce one way of keeping docs, such as Contents blocks, date lines or
a lessons index, are bundled plugins, so a repository that keeps its
docs another way gets no findings from them. Run by name while off, a
bundled check exits 2 instead of reporting a pass.

Where: `factcheck/bundled/__init__.py`, `factcheck/registry.py`
Anchor: `BUNDLED_PACKAGE`

### Text face
_Introduced: 2026-12-08 · Checked: 2026-12-08_

A text face is a face made of several characters: a kaomoji built from kana,
box-drawing and full-width characters, or an ASCII face such as a colon
followed by a parenthesis. Agents use them in chat to show how they feel
and to make their tone clear, and keep them out of everything that
leaves the chat transcript.
The bundled `no-faces` check, `.githooks/commit-msg` and `ship.py pr`
refuse them. Single emoji are not text faces and are not checked.

Where: `factcheck/bundled/no_faces.py`, `AGENTS.md`
Anchor: `FACE_GLYPHS`

### Short-names baseline
_Introduced: 2026-12-08 · Checked: 2026-12-21_

The short-names baseline is a per-file count of one-character Python names that `scripts/check`
holds each file to. A file's count may not go up, and a file the
baseline doesn't list must have none. After a cleanup, `update` lowers
the count and the smaller baseline is committed, so the counts only go
down over time. `check` also fails on such a name on a changed line.

Where: `scripts/short_names.py`, `AGENTS.md`
Anchor: `short-names-baseline.json`

### Recent-pages tables
_Introduced: 2026-12-08 · Checked: 2026-12-08_

The recent-pages tables are two generated tables that list the wiki pages edited most recently (by each
page's `_Last modified:` line) and added most recently (by git history,
renames followed). A wiki edit makes them stale; the pre-commit hook
regenerates them, and the `generated` check fails while they are out of
date.

Where: `wiki/meta/scripts/recent_pages.py`, `.githooks/pre-commit`
Anchor: `CHANGED_LIMIT`

### Concept entry
_Introduced: 2026-12-08 · Checked: 2026-12-08_

A concept entry is an entry on this page or the glossary. It contains a term, a one-paragraph
definition, the files that carry it (`Where`) and literal text that must
stay in one of them (`Anchor`). The `concepts` check fails an entry whose
anchor text no longer appears in any `Where` file, so renaming a
concept in the code forces the wiki entry to be updated too.

Where: `wiki/meta/scripts/concepts.py`, `plugins/wiki_concepts.py`
Anchor: `Last swept for new concepts`

### Rung
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A rung is a level of verification for a change. From lowest to highest: tests
pass, self-check passes, parity on a consumer, used. A report names the
highest rung reached and claims nothing above it. Each rung catches
problems the ones below it cannot.

Where: `AGENTS.md`
Anchor: `Say which rung you reached`

### REVIEW finding
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A REVIEW finding comes from a heuristic that can't be sure it is right. It prints
with the `REVIEW` prefix and never fails a run. A hard finding, by
contrast, claims to be correct and fails the run.

Where: `factcheck/findings.py`
Anchor: `review: bool`

### Generated region
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A generated region is a table between two marker comments whose rows are rendered from a
source in the repo. `fix-generated` rewrites it, and the `generated`
check fails while it is out of date. A plugin registers a region to add
one.

Where: `factcheck/genregions.py`
Anchor: `class Region`

### Hand cell
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A hand cell is a column in a generated region that no source can derive, written by a
person and carried over per row when the region is regenerated. A new
row starts with it empty, and the `generated` check reports the empty
cell until it is written.

Where: `factcheck/genregions.py`
Anchor: `hand-written`

### Sibling reviewed line
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A sibling reviewed line is a dated line with a reason, placed on a `-for-agents` sibling, saying
that its source page changed but the sibling needed no edit. It clears the staleness
finding that a newer source date would otherwise raise, without bumping
the sibling's own date.

Where: `factcheck/bundled/siblings.py`
Anchor: `Sibling reviewed`

### Scope
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A scope is a named set of files that a check reads, set in `[scopes]`: `docs` for the
claim checks and `pages` for the page-shape checks. With no config both
are every non-symlink markdown file.

Where: `factcheck/config.py`
Anchor: `def scope`

### Plugin
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A plugin is a Python file in the consuming repository, named in `[plugins] load`, that
registers its own checks or generated regions through factcheck's public
modules. Repo-specific checks live there, not in factcheck.

Where: `factcheck/plugins.py`
Anchor: `def load`

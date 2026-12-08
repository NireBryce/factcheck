# Recently introduced concepts

_Last modified: 2026-12-08_

Terms, conventions and mechanisms this repo introduced, newest first, so
a reader who meets one without a definition can look it up. The page
stays under the wiki's 1,000-word long-page threshold;
`wiki/meta/scripts/concepts.py rotate` moves the oldest entries to the
[glossary](glossary.md) when it overflows. Format, checks and the Haiku
relevance pass: skill `wiki-concepts`.

_Last swept for new concepts: 2026-12-08_

## Entries

### Text face
_Introduced: 2026-12-08 · Checked: 2026-12-08_

A face drawn from several characters: a kaomoji built from kana, box
drawing and full-width glyphs, or an ASCII face such as a colon and a
parenthesis. Agents use them in chat to show how they feel and to make
tone clear, and keep them out of everything that leaves the transcript.
`scripts/check`, `.githooks/commit-msg` and `ship.py pr` refuse them.
Single emoji are not text faces and are not checked.

Where: `scripts/no_faces.py`, `AGENTS.md`
Anchor: `FACE_GLYPHS`

### Short-names baseline
_Introduced: 2026-12-08 · Checked: 2026-12-08_

A per-file count of one-character Python names that `scripts/check`
holds each file to. A count may not rise, and a file the baseline
doesn't list must have none; after a cleanup, `update` lowers the count
and the smaller file is committed, so the baseline only shrinks.

Where: `scripts/short_names.py`, `AGENTS.md`
Anchor: `short-names-baseline.json`

### Recent-pages tables
_Introduced: 2026-12-08 · Checked: 2026-12-08_

Two generated tables list the wiki pages edited most recently (by each
page's `_Last modified:` line) and added most recently (by git history,
renames followed). A wiki edit makes them stale; the pre-commit hook
regenerates them, and the `generated` check fails while they are out of
date.

Where: `wiki/meta/scripts/recent_pages.py`, `.githooks/pre-commit`
Anchor: `CHANGED_LIMIT`

### Concept entry
_Introduced: 2026-12-08 · Checked: 2026-12-08_

An entry on this page or the glossary: a term, a one-paragraph
definition, the files that carry it (`Where`) and literal text that must
stay in one of them (`Anchor`). The `concepts` check fails an entry whose
anchor has left every `Where` file, which is how a rename reaches the
wiki.

Where: `wiki/meta/scripts/concepts.py`, `plugins/wiki_concepts.py`
Anchor: `Last swept for new concepts`

### Rung
_Introduced: 2026-10-30 · Checked: 2026-12-08_

One step on the ladder of how far a change was verified: tests pass,
self-check passes, parity on a consumer, used. A report names the
highest rung reached and claims nothing above it; each rung finds
defects the one below cannot.

Where: `AGENTS.md`
Anchor: `Say which rung you reached`

### REVIEW finding
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A finding from a heuristic that can't be sure. It prints with the
`REVIEW` prefix and never fails a run; a hard finding is a claim that it
is right.

Where: `factcheck/findings.py`
Anchor: `review: bool`

### Generated region
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A table between two marker comments whose rows are rendered from a
source in the repo. `fix-generated` rewrites it, and the `generated`
check fails while it is out of date. A plugin registers a region to add
one.

Where: `factcheck/genregions.py`
Anchor: `class Region`

### Hand cell
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A column in a generated region that no source can derive, written by a
person and carried over per row when the region is regenerated. A new
row starts with it empty, and the `generated` check reports the empty
cell until it is written.

Where: `factcheck/genregions.py`
Anchor: `hand-written`

### Sibling reviewed line
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A dated line with a reason, on a `-for-agents` sibling, saying its
source changed and the sibling needs no edit. It clears the staleness
finding that a newer source date would otherwise raise, without bumping
the sibling's own date.

Where: `factcheck/checks/siblings.py`
Anchor: `Sibling reviewed`

### Scope
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A named set of files a check reads, set in `[scopes]`: `docs` for the
claim checks and `pages` for the page-shape checks. With no config both
are every non-symlink markdown file.

Where: `factcheck/config.py`
Anchor: `def scope`

### Plugin
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A Python file in the consuming repo, named in `[plugins] load`, that
registers its own checks or generated regions through factcheck's public
modules. Repo-specific checks live there, not in factcheck.

Where: `factcheck/plugins.py`
Anchor: `def load`

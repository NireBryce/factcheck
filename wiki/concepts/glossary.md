# Concepts glossary

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This page holds concepts that have moved off
[recently introduced concepts](recent.md) because they are older, in
alphabetical order. Entries are moved here
by `wiki/meta/scripts/concepts.py rotate`. They keep the same format and
the same checks: the `concepts` check fails an entry whose anchor text
is gone, and the Haiku pass in skill `wiki-concepts` reviews the meaning
of any entry that has not been checked recently. Delete an entry whose concept the repo
no longer has; git history keeps it.

## Entries
### Concept entry
_Introduced: 2026-12-08 · Checked: 2026-12-08_

A concept entry is an entry on this page or the glossary. It contains a term, a one-paragraph
definition, the files that carry it (`Where`) and literal text that must
stay in one of them (`Anchor`). The `concepts` check fails an entry whose
anchor text no longer appears in any `Where` file, so renaming a
concept in the code forces the wiki entry to be updated too.

Where: `wiki/meta/scripts/concepts.py`, `plugins/wiki_concepts.py`
Anchor: `Last swept for new concepts`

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

### Plugin
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A plugin is a Python file in the consuming repository, named in `[plugins] load`, that
registers its own checks or generated regions through factcheck's public
modules. Repo-specific checks live there, not in factcheck.

Where: `factcheck/plugins.py`
Anchor: `def load`

### REVIEW finding
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A REVIEW finding comes from a heuristic that can't be sure it is right. It prints
with the `REVIEW` prefix and never fails a run. A hard finding, by
contrast, claims to be correct and fails the run.

Where: `factcheck/findings.py`
Anchor: `review: bool`

### Rung
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A rung is a level of verification for a change. From lowest to highest: tests
pass, self-check passes, parity on a consumer, used. A report names the
highest rung reached and claims nothing above it. Each rung catches
problems the ones below it cannot.

Where: `AGENTS.md`
Anchor: `Say which rung you reached`

### Scope
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A scope is a named set of files that a check reads, set in `[scopes]`: `docs` for the
claim checks and `pages` for the page-shape checks. With no config both
are every non-symlink markdown file.

Where: `factcheck/config.py`
Anchor: `def scope`

### Sibling reviewed line
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A sibling reviewed line is a dated line with a reason, placed on a `-for-agents` sibling, saying
that its source page changed but the sibling needed no edit. It clears the staleness
finding that a newer source date would otherwise raise, without bumping
the sibling's own date.

Where: `factcheck/bundled/siblings.py`
Anchor: `Sibling reviewed`

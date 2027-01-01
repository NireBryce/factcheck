# Concepts glossary

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page holds, in alphabetical order, the concept entries that are
too old to stay on [recently introduced concepts](recent.md).
`wiki/meta/scripts/concepts.py rotate` moves entries here when that
page passes its length limit. They keep the same format and
the same checks: the `concepts` check fails an entry whose anchor text
is gone, and the relevance pass in skill `wiki-concepts`, a call to the
Haiku model through `claude -p`, rereads the meaning of any entry whose
`Checked` date is old. Delete an entry whose concept the repo
no longer has; git history keeps it.

## Entries
### Bundled plugin
_Introduced: 2026-12-12 · Checked: 2026-12-12_

A bundled plugin is a check that ships with factcheck but runs only in a
repository whose config lists it under `[plugins] bundled`. Checks that
enforce one way of keeping docs, such as Contents blocks, date lines or
a lessons index, are bundled plugins, so a repository that keeps its
docs another way gets no findings from them. When a bundled check is
not listed in the config, running it by name prints how to turn it on
and exits 2, so a switched-off check never reports a pass.

Where: `factcheck/bundled/__init__.py`, `factcheck/registry.py`
Anchor: `BUNDLED_PACKAGE`

### Concept entry
_Introduced: 2026-12-08 · Checked: 2026-12-08_

A concept entry is an entry on the recent-concepts page or the glossary. It contains a term, a one-paragraph
definition, the files that carry it (`Where`) and literal text that must
stay in one of them (`Anchor`). The `concepts` check fails an entry whose
anchor text no longer appears in any `Where` file, so renaming a
concept in the code forces the wiki entry to be updated too.

Where: `wiki/meta/scripts/concepts.py`, `plugins/wiki_concepts.py`
Anchor: `Last swept for new concepts`

### Condensed sibling
_Introduced: 2026-10-30 · Checked: 2026-12-21_

A condensed sibling is a `<page>-for-agents.md` wiki page that restates
a long page's facts, paths and commands without the explanation, for an
agent to read mid-task. A page over the wiki's long-page word count
needs a sibling or a `## Quick facts` first section. The bundled
`siblings` check fails a sibling dated before its source.

Where: `factcheck/bundled/siblings.py`, `wiki/meta/styleguide.md`
Anchor: `-for-agents`

### Consumer
_Introduced: 2026-12-08 · Checked: 2026-12-21_

A consumer, or consuming repository, is a repository that runs factcheck
on its own docs, normally pinned to a revision on `main`. A change to the
plugin API breaks consumers' plugins, which is why its signatures are
announced in the PR.

Where: `AGENTS.md`
Anchor: `Consuming repositories pin`

### Fixer
_Introduced: 2026-10-30 · Checked: 2026-12-21_

A fixer is a factcheck command that rewrites files instead of reporting
findings, such as `fix-generated`, `fix-portals` or `fix-refs`. `check`
never runs a fixer; you run one by name. Fixers register with `@fixer`,
in a table separate from the checks.

Where: `factcheck/fixers.py`
Anchor: `def fixer(`

### Generated region
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A generated region is a table between two marker comments whose rows are rendered from a
source in the repo. `fix-generated` rewrites it, and the `generated`
check fails while it is out of date. To add a generated region, a
plugin registers a `Region` for it.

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

### Pin
_Introduced: 2026-11-05 · Checked: 2026-12-21_

A pin is a `[[pins]]` config entry that names one region of a file by its
structure: a `line`, a `start` text with an optional `end`, a `heading`,
or a text portal. Tests and tools refer to the region by the pin's id
instead of by line numbers, and the `pins` check fails when a pin no
longer resolves to exactly one region.

Where: `factcheck/pins.py`, `factcheck/checks/pins.py`
Anchor: `class PinError`

### Plugin
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A plugin is a Python file that registers its own checks or generated
regions through factcheck's public modules. A repository plugin lives
in the consuming repository and is named in `[plugins] load`;
repo-specific checks go there. A bundled plugin ships with factcheck
instead (see Bundled plugin on the recent-concepts page).

Where: `factcheck/plugins.py`
Anchor: `def load`

### Recent-pages tables
_Introduced: 2026-12-08 · Checked: 2026-12-08_

The recent-pages tables are two generated tables that list the wiki pages edited most recently (by each
page's `_Last modified:` line) and added most recently (by git history,
renames followed). A wiki edit makes them stale; the pre-commit hook
regenerates them, and the `generated` check fails while they are out of
date.

Where: `wiki/meta/scripts/recent_pages.py`, `.githooks/pre-commit`
Anchor: `CHANGED_LIMIT`

### REVIEW finding
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A REVIEW finding comes from a heuristic that can't be sure it is right. It prints
with the `REVIEW` prefix and fails a run only under `--fail-on-review`. A hard finding, by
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

A scope is a named set of files that a check reads, set in `[scopes]`.
The built-in names are `docs`, read by the checks that test claims in
prose, and `pages`, read by the checks of page layout (dates, Contents,
siblings); a config may define more, such as `portals`. A scope the config
does not define is every non-symlink markdown file.

Where: `factcheck/config.py`
Anchor: `def scope`

### Self-check
_Introduced: 2026-12-08 · Checked: 2026-12-21_

The self-check is factcheck run over this repository's own docs, with
the config in `.agents/factcheck`. `scripts/check` runs it after the
tests, and "self-check passes" is the second rung of verification.

Where: `AGENTS.md`
Anchor: `*Self-check passes*`

### Short-names baseline
_Introduced: 2026-12-08 · Checked: 2026-12-21_

The short-names baseline is a per-file count of one-character Python names that `scripts/check`
holds each file to. A file's count may not go up, and a file the
baseline doesn't list must have none. After a cleanup, `update` lowers
the count and the smaller baseline is committed, so the counts only go
down over time. `check` also fails on such a name on a changed line.

Where: `scripts/short_names.py`
Anchor: `short-names-baseline.json`

### Sibling reviewed line
_Introduced: 2026-10-30 · Checked: 2026-12-08_

A sibling reviewed line is a dated line with a reason, placed on a `-for-agents` sibling, saying
that its source page changed but the sibling needed no edit. It clears the staleness
finding that a newer source date would otherwise raise, without bumping
the sibling's own date.

Where: `factcheck/bundled/siblings.py`
Anchor: `Sibling reviewed`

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

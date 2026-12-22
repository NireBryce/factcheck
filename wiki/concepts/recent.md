# Recently introduced concepts

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists the terms, conventions and mechanisms this repository
introduced, newest first, so a reader who meets one without a definition can look it up.
The `concepts` check fails when this page passes the wiki's word count
for long pages (`[siblings] required-words`, 1,000 here). Run
`wiki/meta/scripts/concepts.py rotate` to move the oldest entries to
the [glossary](glossary.md). Skill `wiki-concepts`
describes the entry format, the checks, and the Haiku relevance pass.

_Last swept for new concepts: 2026-12-08_

## Entries

### Declared reads
_Introduced: 2026-12-21 · Checked: 2026-12-21_

A check or fixer declares the config keys it reads with
`reads={section: (key, ...)}` on `@check` or `@fixer`. The
`config-keys` check reports a section or key in the config that no
declaration covers, as a REVIEW, so a misspelled key does not silently
fall back to its default. A check without `reads` declares nothing, and
the section named after it accepts any key.

Where: `factcheck/registry.py`, `factcheck/checks/config_keys.py`, `tests/test_config_keys.py`
Anchor: `reads=`

### Promotion
_Introduced: 2026-12-21 · Checked: 2026-12-21_

Every change lands on `experimental`, the default branch, through a PR.
A promotion is a PR from `experimental` to `main` that the user merges,
with a merge commit, when they decide `experimental` is ready; `main` moves no other
way, and release tags go on it. `origin/main..origin/experimental` lists
what the next promotion will carry.

Where: `.agents/skills/ship/SKILL.md`, `scripts/ship.py`, `.agents/hooks/git-guard-pretooluse.sh`
Anchor: `promotion PR`

### Mirror
_Introduced: 2026-12-21 · Checked: 2026-12-21_

A mirror is a `[[mirrors]]` config entry that names an original region
and a copy, its `source` and `target`, each a pinned region of a file.
The `mirrors` check reports MIRROR DRIFT when the copy differs, and
`fix-mirrors` rewrites the copy from the original.

Where: `factcheck/checks/mirrors.py`, `wiki/guides/keeping-copies-in-step.md`
Anchor: `MIRROR DRIFT`

### Required block
_Introduced: 2026-12-21 · Checked: 2026-12-21_

A required block is a library block that every file of a scope must
carry near its top, under its title and date line. This repository uses
one for the notice that an LLM wrote the page. The `required-blocks`
check reports a page without the block or with text above it; the
`blocks` check keeps each copy identical to the library file.

Where: `plugins/required_blocks.py`, `.agents/factcheck`
Anchor: `BLOCK POSITION`

### Executable walk-through
_Introduced: 2026-12-21 · Checked: 2026-12-21_

A book chapter that holds `walkthrough:` comments is run by the test
suite. An HTML comment before a fenced block marks it as commands to
run, with their expected output, or as the content of a file to write.
The test fails when a command prints something other than what the
chapter shows.

Where: `tests/test_book_walkthrough.py`, `book/src/`
Anchor: `walkthrough: run`

### Unlisted chapter
_Introduced: 2026-12-21 · Checked: 2026-12-21_

An unlisted chapter is a file in the book's source directory that
`SUMMARY.md` does not link. mdBook builds only the chapters
`SUMMARY.md` links, so an unlisted chapter is left out of the published
book with no warning. The `book-summary` check reports one.

Where: `plugins/book_summary.py`
Anchor: `BOOK UNLISTED`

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
docs another way gets no findings from them. When a bundled check is
not listed in the config, running it by name prints how to turn it on
and exits 2, so a switched-off check never reports a pass.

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

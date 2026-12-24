# Recently introduced concepts

_Last modified: 2026-12-24_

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

### Lessons table
_Introduced: 2026-12-24 · Checked: 2026-12-24_

The lessons table lists mistakes made while working on factcheck, each
with its rule and its Home, the file that holds the rule. The
`lessons-index` check fails a row whose Home names nothing that exists.

Where: `wiki/internals/lessons-learned.md`, `.agents/factcheck`
Anchor: `What happened`

### Retelling
_Introduced: 2026-12-23 · Checked: 2026-12-23_

A retelling is a wiki section that gives a person the procedure a skill
gives an agent. A `retells` marker under its heading names the skill
section and holds a digest of both sides. The `retells` check fails when
either changes, until someone compares them and records it.

Where: `plugins/retells.py`, `.agents/skills/wiki-sync/SKILL.md`
Anchor: `STALE RETELLING`

### Grouped layout
_Introduced: 2026-12-22 · Checked: 2026-12-22_

The grouped layout prints a run's findings by file, with a closing count,
for a person at a terminal. Output that does not go to a terminal keeps one
line per finding, so scripts can search it. `--format` selects a layout.

Where: `factcheck/report.py`, `book/src/findings.md`
Anchor: `grouped`

### Paraphrase comparison
_Introduced: 2026-12-21 · Checked: 2026-12-22_

The paraphrase comparison is the part of the `restatement` check that
scores two sections by the words they share, in any order, and reports a
pair at `paraphrase-min` or above. It finds a passage retold in other
sentences, and runs only with `[restatement] paraphrase = true`.

Where: `factcheck/checks/restatement.py`, `wiki/guides/finding-retold-passages.md`
Anchor: `paraphrase-min`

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
`SUMMARY.md` does not link. mdBook leaves it out of the published book
and prints no warning. The `book-summary` check reports it.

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

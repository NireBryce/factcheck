# Maintaining the book

_Last modified: 2026-12-25_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page says where the book lives, what checks it, and how to build
and change it. The book is an mdBook under `book/`. `SUMMARY.md` puts
the teaching chapters first and the reference chapters after them.

## Contents

- [Files](#files)
- [What checks the book](#what-checks-the-book)
- [Changing an executable chapter](#changing-an-executable-chapter)
- [Building and publishing](#building-and-publishing)
- [Writing rules for the book](#writing-rules-for-the-book)

## Files

- `book/book.toml` is mdBook's config. `create-missing = false` makes
  a build fail on a `SUMMARY.md` entry whose file is missing, where
  mdBook would otherwise create an empty chapter.
- `book/src/SUMMARY.md` is the table of contents. mdBook builds only the
  chapters it links.
- `book/src/*.md` are the chapters.
- `scripts/book_pages_links.py` rewrites the chapters' links into the
  repository (`../../README.md`) into GitHub URLs, on a copy of the
  book, for the published site.
- `.github/workflows/book.yml` builds the book on every push and pull
  request that touches it, and publishes it to GitHub Pages from
  `main`.

## What checks the book

- **factcheck's self-check.** `.agents/factcheck` puts
  `book/src/**/*.md` in the `docs` scope, so `links`, `anchors`,
  `paths`, `docrefs` and the other claim checks read the chapters. The
  two chapters that hold a checks table, `checks.md` and
  `bundled-plugins.md`, are also in the `pages` scope, which the
  `generated` check reads. No chapter carries a date line or a Contents
  block.
- **The `book-summary` check** (`plugins/book_summary.py`) fails on a
  chapter file `SUMMARY.md` does not link, and on a `YYYY-MM-DD` date in
  chapter prose.
- **The walk-through test** (`tests/test_book_walkthrough.py`) runs
  every chapter that holds a `walkthrough:` directive, and fails when a
  command prints something other than what the chapter shows.
- **The book workflow** runs `mdbook build`, which fails on a
  `SUMMARY.md` entry whose file is missing.

## Changing an executable chapter

A chapter is executable when it holds at least one of the HTML comments
below. The test finds every such chapter itself, so a new chapter needs
no entry anywhere else. The comment before a fenced block tells the test
what the block is:

- `<!-- walkthrough: run -->` before a `console` block: each line that
  starts with `$ ` is a command, and the lines under it are its
  expected output, compared exactly.
- `<!-- walkthrough: file PATH -->` before a block: the block is the
  whole content of PATH, relative to the directory the chapter's last
  `cd` moved to.

A block with no comment is not run. A `console` block always needs the
`walkthrough: run` comment: the test fails on one without it, so a
misspelled comment cannot leave a block of commands unrun. Each chapter
runs in its own temporary directory, so a chapter cannot depend on
another's files. The test's docstring gives the rest: the commands run
under bash, and `factcheck` is this checkout's `bin/factcheck`. Each
`$ ` line runs in a new `bash -c` with stderr merged into stdout, so
shell state does not carry from one line to the next. The runner
handles two kinds of line itself, so their effect carries across
lines: a line that starts with `cd `, whose remainder is the directory,
and a line that is exactly `echo $?`. `export`, shell variables and
`cd a && b` do not carry.

To change a step, edit the chapter, then run:

```sh
python3 -m unittest tests.test_book_walkthrough
```

A failure prints the block's line, the command, and the chapter's
output next to the printed output. When a change to factcheck changes a
message the chapter quotes, paste the new output into the chapter in the
same commit.

Avoid output that changes from day to day or machine to machine, such as
today's date or an absolute path: the test compares it exactly. The
walk-through's date lines use a fixed past date for this reason.

## Building and publishing

Build and preview the book locally with
[mdBook](https://rust-lang.github.io/mdBook/guide/installation.html):

```sh
mdbook serve book                      # with mdBook installed
nix run nixpkgs#mdbook -- serve book   # with Nix, without installing mdBook
```

Links into the repository work in a checkout and on GitHub, but not on
the local preview; the published site rewrites them.

The workflow publishes to GitHub Pages because the repository's Pages
source is set to "GitHub Actions" (Settings, Pages). Without that
setting the deploy job fails and the build job still checks the book.

## Writing rules for the book

The book follows `AGENTS.md`, "Write plainly", like the rest of the
repository, plus these rules, which come from nixos-configs' book:

- Point at the file or command that lists something instead of writing
  a count or a date in prose. `docrefs` reports a bare count, and
  `book-summary` reports a date.
- Show each command with its output, in a walk-through block the test
  runs, instead of describing what the output looks like.
- Explain a term in one sentence at first use, and link the reference
  chapter or wiki page that defines it in full. Don't copy a reference
  table into a teaching chapter.
- Write "the maintainer" for the person who owns the repository, as the
  README does.

See also: [how a run works](how-a-run-works.md) ·
[internals index](00-INDEX.md)

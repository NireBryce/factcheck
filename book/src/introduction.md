# Introduction

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

factcheck is a command-line tool that checks a repository's documentation
against the repository itself. It reads markdown files, picks out the
claims in them that a program can test, and reports each claim that no
longer holds. A link to a file that was renamed, a `#fragment` whose
heading was reworded and a mention of a path that git no longer tracks
are all claims of this kind.

Prose goes stale without any error. Renaming a file does not update the
sentences that name it, and nothing fails until a reader follows the
link. factcheck makes that failure happen at commit time instead: run
from a git hook or from CI, it exits with status 1 when a claim is wrong.

## Who this book is for

This book is for a reader who maintains a repository with markdown docs
and wants to know whether factcheck fits it. It assumes you can use git
and a shell. It does not assume you know Python, except in the one step
that writes a plugin.

## What the book covers

- [A walk-through](walkthrough.md) builds a small repository, breaks its
  docs the way a rename does, and uses factcheck to find and fix each
  break. It then adds a config file, a plugin and a git hook. Every
  command in it is shown with the output it prints.
- [How a run works](how-it-works.md) explains the terms the output uses:
  scopes, checks, findings, hard and REVIEW, fixers and plugins.
- [Going further](going-further.md) says where each topic is covered in
  full.

The book teaches how factcheck works and leaves the reference to other
files, so that each fact has one place to be updated. The
[README](../../README.md) is the manual. It lists every
check, every config key and the exit statuses. The
[wiki](../../wiki/00-INDEX.md) holds the longer guides, such as rolling
factcheck out on an existing repository and writing a plugin.

## How this book is kept accurate

The notice at the top of each chapter says who wrote it. Two mechanical
checks back up the maintainer's review:

- The walk-through is executed by the test suite
  (`tests/test_book_walkthrough.py`). The test runs every command the
  chapter shows, in a temporary directory, and fails when the output
  differs from the output printed in the chapter. A change to a
  message that the chapter quotes fails the tests until the chapter is
  updated.
- factcheck checks the book as part of its own self-check. Links,
  anchors and backticked paths are checked as they are in the rest of
  the docs, and the `book-summary` check fails when a chapter is missing
  from `SUMMARY.md`, the file mdBook builds the table of contents from.

Links of the form `../../README.md` point at files in the repository.
They work when you read the chapters on GitHub or in a checkout; the
published site rewrites them to GitHub URLs when it builds
(`scripts/book_pages_links.py`).

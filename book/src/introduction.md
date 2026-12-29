# Introduction

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

factcheck is a command-line tool that checks a repository's documentation
against the repository itself. It reads markdown files, picks out the
claims in them that a program can test, and reports each claim that no
longer holds. A link to a file that was renamed, a `#fragment` whose
heading was reworded and a mention of a path that git no longer tracks
are all claims of this kind.

Git accepts a commit that renames a file and leaves the old name in the
docs. In a repository without factcheck, the wrong name stays there until
a reader notices it. Run from a git hook or from CI, factcheck reports the
wrong claim when the change is committed, and exits with status 1.

## Who this book is for

This book is for a reader who maintains a repository with markdown docs
and wants to know whether factcheck fits it. It assumes you can use git
and a shell. It does not assume you know Python, except where a chapter
writes a plugin: the walk-through's Write a plugin section and the
Generating a table chapter.

## What the book covers

- [A walk-through](walkthrough.md) takes factcheck from installing it to
  running it from a git hook, on a repository you build as you read.
- [Keeping copies in step](keeping-copies-in-step.md) shows how to keep
  text that appears in several files the same, with text portals filled from a
  portal library and with mirrors that copy one region of a file over
  another. It also covers pins, which name a region of a file so a test
  or script can refer to it without line numbers.
- [Generating a table](generating-a-table.md) writes a plugin that
  renders a table from the repository's files, and shows how factcheck
  keeps the hand-written column of that table.
- [How a run works](how-it-works.md) explains the terms the output uses:
  scopes, checks, findings, hard and REVIEW, fixers and plugins.
- [Going further](going-further.md) says where each topic is covered in
  full.

The chapters after those are the reference, to look things up in:

- [Setting up factcheck](setting-up.md) covers installing, commands, the
  config file, git hooks and CI.
- [The checks](checks.md) and [Bundled plugins](bundled-plugins.md) list
  every check, what it tests and the settings it reads.
- [Findings and exit statuses](findings.md) explains a run's output.
- [Text portals, mirrors and pins](blocks-mirrors-pins.md) lists every selector
  and setting for keeping copies the same.
- [Plugin API](plugin-api.md) is for writing a check of your own.

Read the README's [Easy to miss](../../README.md#easy-to-miss) section
before relying on a run that reports no findings. The
[wiki](../../wiki/00-INDEX.md) holds the longer guides, such as rolling
factcheck out on an existing repository and writing a plugin.

## How this book is kept accurate

The test suite runs every command the teaching chapters show and compares
the output, and factcheck checks the book's links and table of contents as
part of its own self-check.
[Maintaining the book](../../wiki/internals/maintaining-the-book.md)
in the wiki says how both work.

Links of the form `../../README.md` point at files in the repository.
They work when you read the chapters on GitHub or in a checkout; the
published site rewrites them to GitHub URLs when it builds.

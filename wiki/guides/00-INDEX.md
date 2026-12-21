# Guides for using factcheck

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This folder holds guides for a maintainer who runs factcheck on their
own repository. The [README](../../README.md) is the reference for
every check and config key; these pages give the order to do things in
and the reasons. Read the book's
[walk-through](../../book/src/walkthrough.md) first for a hands-on
introduction.

## Contents

- [Pages](#pages)

## Pages

- [rolling-out-factcheck.md](rolling-out-factcheck.md) gives an order
  for turning factcheck on in a repository whose docs already exist,
  from the first run to moving the pin.
- [writing-a-plugin.md](writing-a-plugin.md) takes a
  repository-specific check from its first line to a fixture test and a
  run on the real docs.
- [keeping-copies-in-step.md](keeping-copies-in-step.md) chooses
  between a generated region, a marked block, a mirror and a pin for
  text that appears in more than one place, and lists the mistakes the
  checks report.

See also: [../00-INDEX.md](../00-INDEX.md)

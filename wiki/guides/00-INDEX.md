# Guides for using factcheck

_Last modified: 2026-12-22_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This folder holds guides for a maintainer who runs factcheck on their
own repository. The book's [checks table](../../book/src/checks.md) is the
reference for every check and config key; these pages give the order to do things in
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
- [moving-a-plugin-into-factcheck.md](moving-a-plugin-into-factcheck.md)
  says when a plugin belongs in factcheck, as a core check or a bundled
  plugin, and how to move it with a parity run.
- [keeping-copies-in-step.md](keeping-copies-in-step.md) chooses
  between a generated region, a marked block, a mirror and a pin for
  text that appears in more than one place, and lists the mistakes the
  checks report.
- [finding-retold-passages.md](finding-retold-passages.md) explains the
  `restatement` check's paraphrase comparison: how it scores two
  sections, how to choose a threshold, and what it misses.

See also: [../00-INDEX.md](../00-INDEX.md)

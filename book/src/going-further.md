# Going further

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This chapter lists where each topic the book touched is covered in full.

## To adopt factcheck in a repository

- [Rolling out factcheck](../../wiki/guides/rolling-out-factcheck.md) in
  the wiki gives an order for turning checks on in a repository whose
  docs already exist, and what to do with the first run's findings.
- "Using factcheck in a repository" in the
  [README](../../README.md#using-factcheck-in-a-repository) shows how to
  pin a revision, run factcheck from a git hook, and run it in GitHub
  Actions.
- The README's [Status](../../README.md#status-experimental----review-findings-and-review-the-checks-before-trusting-either)
  section says how stable the config keys and the plugin API are.

## To look up a check or a config key

- The README's [checks table](../../README.md#the-checks) and
  [bundled plugins table](../../README.md#bundled-plugins) list every
  check, what it tests and the settings it reads.
- `factcheck <check-name> --help` prints one check's usage and summary.
- [Pins](../../README.md#pins) and
  [Marked blocks and mirrors](../../README.md#marked-blocks-and-mirrors)
  in the README are the reference for the checks the
  [Keeping copies in step](keeping-copies-in-step.md) chapter uses.
  The docstring of `factcheck/genregions.py` describes generated
  regions, which [Generating a table](generating-a-table.md) uses. The
  wiki's [guide](../../wiki/guides/keeping-copies-in-step.md) to them
  covers generated regions and the mistakes each check reports.

## To write a check of your own

- The wiki's [plugin guide](../../wiki/guides/writing-a-plugin.md) takes
  a plugin from its first line to a fixture test.
- [Plugins](../../README.md#plugins) in the README is the API reference.
- `plugins/example/pending-decisions.py` is the smallest real plugin, and
  `examples/nixos-plugins/` holds larger ones written for the repository
  factcheck was extracted from.

## To change factcheck itself

- [AGENTS.md](../../AGENTS.md) is the contributor guide. Coding agents
  load it automatically, and its rules apply to human contributors too.
- The wiki's [internals](../../wiki/internals/00-INDEX.md) pages follow a
  run through the code and give the steps for adding a check.
- [Extraction](../../wiki/internals/extraction.md) in the wiki says how
  a check moves between factcheck and a repository that uses it.
- The wiki's [index](../../wiki/00-INDEX.md) lists every page by task.

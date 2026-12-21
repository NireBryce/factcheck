# Adding a check to factcheck

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This page gives the steps for adding a check to factcheck itself, as a
core check or a bundled plugin. A check that only one repository needs
is a plugin in that repository instead; [writing a
plugin](../guides/writing-a-plugin.md) covers that. The rules these
steps follow are in `AGENTS.md`, mainly "Before calling it done" and
"Conventions".

## Contents

- [Choose where the check goes](#choose-where-the-check-goes)
- [Write the module](#write-the-module)
- [Write the fixture test in the same commit](#write-the-fixture-test-in-the-same-commit)
- [Add the README row](#add-the-readme-row)
- [Update the wiki](#update-the-wiki)
- [Verify on a consumer](#verify-on-a-consumer)

## Choose where the check goes

- **Core check** (`factcheck/checks/`): the check tests a fact every
  repository shares, such as whether a link resolves. It may need
  config to know what to compare, but it never enforces a way of
  writing docs.
- **Bundled plugin** (`factcheck/bundled/`): the check enforces one way
  of keeping docs, such as a date line on every page. It runs only where
  `[plugins] bundled` lists it. Add its config keys to `OWN_KEYS` in
  `factcheck/bundled/__init__.py`, so a config that sets them while the
  plugin is off fails.
- **This repository's own plugin** (`plugins/`): the check tests
  factcheck's own docs, such as the README's checks table or the book's
  `SUMMARY.md`. It is not part of the tool, and `.agents/factcheck`
  loads it.

When a default would only suit one repository, make it a config key with
that default, and say in the check's docstring where the default came
from.

## Write the module

1. Create `factcheck/checks/<name>.py` (with `-` in the check name
   written as `_` in the file name). Open it with a docstring whose
   first paragraph starts `<name>:` and says what the check enforces.
   `factcheck <name> --help` prints that paragraph.
2. Register the function with `@check('<name>', order=N)`. `order` sets
   where its findings print in `check`'s output; look at the `order`
   values of the existing checks in `factcheck/checks/` and pick a gap.
3. Import the module in `factcheck/checks/__init__.py`, or in
   `factcheck/bundled/__init__.py` for a bundled plugin.
4. Read files through `cfg.scope(...)` and `read_text`, and markdown
   through `factcheck/mdcore/`
   ([how a run works](how-a-run-works.md#reading-markdown) says why).
5. Report a hard finding only when the check is sure. A heuristic
   reports `Finding(..., review=True)`. Give each kind of finding a
   `see=` line that says how to fix it.
6. Give a check that can be wrong on a correct line an opt-out marker,
   `<!-- <name>-ok: reason -->`, like `path-ok` and `count-ok`.

Use only the standard library and Python 3.11 syntax.

## Write the fixture test in the same commit

Add `tests/test_<name>.py`, built on `factcheck.testing.Tree`. It must
contain at least:

- a test that gives the check the case it was written for and asserts
  the finding's tag;
- a test that gives it correct input and asserts no finding;
- a test for each opt-out marker and each config key.

Copy the inputs from real consumer docs where you can. Then break the
check on purpose and confirm the first test fails. `AGENTS.md`, "Before
calling it done", gives the reasons for each of these.

## Add the README row

The README's checks table is generated from the registry. After the
check is registered, run:

```sh
python3 -m factcheck fix-generated README.md
```

The new row's two hand-written cells, "claims it checks" and "bindings
(config)", start empty, and the `generated` check fails until they are
filled. Write a literal `|` in a cell as `\|`. If the check changes how
a run behaves, such as a new exit-status cause, update the README's
prose sections too.

## Update the wiki

- If the check adds a term readers will meet without a definition, add
  an entry to `wiki/concepts/recent.md` (skill `wiki-concepts`).
- Follow skill `wiki-sync` for any page the change makes stale,
  including [how a run works](how-a-run-works.md) if the check changes
  the order of a run.
- If the check changes output the book's walk-through quotes,
  `tests/test_book_walkthrough.py` fails until the chapter is updated
  ([maintaining the book](maintaining-the-book.md)).

## Verify on a consumer

`scripts/check` passing is the first rung in `AGENTS.md`, "Say which
rung you reached". For a check a consumer will turn on, run it on that
repository before and after the change and compare the findings, as
[rolling out factcheck](../guides/rolling-out-factcheck.md#moving-the-pin)
describes. State the rung you reached in the PR body.

See also: [how a run works](how-a-run-works.md) ·
[internals index](00-INDEX.md)

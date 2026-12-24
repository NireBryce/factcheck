# Adding a check to factcheck

_Last modified: 2026-12-24_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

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
- [Add the row in the book](#add-the-row-in-the-book)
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
  plugin is off fails. A check that reads another bundled plugin's
  section goes in `ALSO_READ_BY` there, or `tests/test_bundled.py`
  fails.
- **This repository's own plugin** (`plugins/`): the check tests
  factcheck's own docs, such as the book's checks tables or its
  `SUMMARY.md`. It is not part of the tool, and `.agents/factcheck`
  loads it.

When a default would only suit one repository, make it a config key with
that default, and say in the check's docstring where the default came
from.

## Write the module

1. Create `factcheck/checks/<name>.py`, or `factcheck/bundled/<name>.py`
   for a bundled plugin (with `-` in the check name written as `_` in
   the file name). Open it with a docstring whose
   first paragraph starts `<name>:` and says what the check enforces.
   `factcheck <name> --help` prints that paragraph.
2. Register the function with `@check('<name>', order=N)`. The
   function takes `(root, cfg)`, the repository root as a `Path` and the
   loaded `Config`, and returns a list of `Finding` objects. `order`
   sets where the check runs, and so where its findings print, in
   `check`'s output: lower runs first, and equal values run in
   registration order. A check without `order` runs after all ordered
   checks. List the values in use with
   `grep -rn "order=" factcheck/checks factcheck/bundled`.
   Declare every config key the check reads with
   `reads={'<section>': ('<key>', ...)}`, `{}` when it reads none: the
   test in `tests/test_config_keys.py` fails on a `cfg.section` read
   that no `reads` declares, and the `config-keys` check reports a key
   in a config that none declares.
3. Import the module in `factcheck/checks/__init__.py`, or in
   `factcheck/bundled/__init__.py` for a bundled plugin.
4. Read files through `cfg.scope(...)` and `read_text`, and markdown
   through `factcheck/mdcore/`
   ([how a run works](how-a-run-works.md#reading-markdown) says why).
   Split it with `split_lines`. Checks that read one setting share a
   function, which reads every configured entry.
5. Report a hard finding only when the check is sure. A heuristic
   reports `Finding(..., review=True)`. Pass each kind of finding a
   `see='...'` argument that says how to fix it; the run prints each
   distinct piece of advice once, after all findings, as
   `-> TAG: see <advice>`.
6. Give a check that can be wrong on a correct line an opt-out marker,
   `<!-- <name>-ok: reason -->`, like `path-ok` and `count-ok`. Each
   check matches its own marker; copy `PATH_OK` in
   `factcheck/checks/paths.py` and skip any line it matches.

Use only the standard library and Python 3.11 syntax.

## Write the fixture test in the same commit

Add `tests/test_<name>.py`, built on `factcheck.testing.Tree`. Write
the two tests the plugin guide's
[Test it against the case it exists to catch](../guides/writing-a-plugin.md#test-it-against-the-case-it-exists-to-catch)
describes, a case the check must report and one it must pass, then
break the check on purpose as it says. A check in factcheck also needs
a test for each opt-out marker and each config key, so that each one
is shown to change what the check reports. `AGENTS.md`, "Before calling
it done", gives the reason for the fixture test.

## Add the row in the book

The book's checks tables are generated from the registry:
`fix-generated` adds a core check's row to `book/src/checks.md`, and a
bundled plugin's row to `book/src/bundled-plugins.md`. After the check is
registered, run it on that page:

```sh
python3 -m factcheck fix-generated book/src/checks.md
```

The new row's two hand-written cells, "what it checks" and "settings
it reads", start empty, and the `generated` check fails until they are
filled. Write one sentence in "what it checks". The row links to
`#<name>`, so also add a section headed with the backticked name
after the table, giving the details; the `anchors` check fails until it
exists. Write a literal `|` in a cell as `\|`: an unescaped one changes
the number of columns in the row, which the `generated` check reports as
GEN ERROR. If the check changes how
a run behaves, such as a new exit-status cause, update the
book's `findings.md` too. A check that stays off until a config turns it on
is also listed in the README, under "Easy to miss".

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

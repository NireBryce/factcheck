# How a run works in the code

_Last modified: 2026-12-22_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page follows one `factcheck check` through the modules that run
it, so a contributor knows which file to open for each step. Each module
opens with a docstring that explains its rules and the bugs that shaped
them; this page names the module and the function, and the docstring
holds the detail. The book's [How a run works](../../book/src/how-it-works.md)
chapter explains the same steps from the user's side.

## Contents

- [The order of a run](#the-order-of-a-run)
- [Registration](#registration)
- [Reading markdown](#reading-markdown)
- [Reading the repository](#reading-the-repository)
- [Generated regions, pins and blocks](#generated-regions-pins-and-blocks)
- [Where the tests are](#where-the-tests-are)

## The order of a run

`factcheck/cli.py` (`main`) handles every command. In order, it:

1. Parses the global flags (`--root`, `--config`, `--skip`, `--help`).
   An unknown flag, or a flag missing its value, returns exit status 2.
   `--help` is answered here (`_help_after_plugins`): at once for a
   built-in command, and after reading the config and loading its
   plugins for any other name, which may be a plugin's check.
2. Resolves the root: `--root`, else the positional argument after
   `check` or a check name, else the current directory.
3. Loads the config with `config.load` (`factcheck/config.py`):
   `--config`, else `<root>/.agents/factcheck`, else the legacy
   `<root>/factcheck.toml`, else defaults. A `ConfigError`, such as
   text that is not TOML, returns 2.
4. Dispatches a fixer (`factcheck/fixers.py`) or a pin tool
   (`pin-gen`, `pin-show`, in `factcheck/pintool.py`) if the command
   names one. An unknown name loads the plugins first, to learn
   whether its argument is a fixer's file or a check's root.
   `fix-generated` loads the plugins itself, for their regions.
5. Loads the plugins with `plugins.load` (`factcheck/plugins.py`): it
   validates each `[plugins] bundled` name against the bundled checks,
   fails when the config sets a key that only an off bundled plugin
   reads (`OWN_KEYS`), puts `[plugins] paths` on `sys.path`, then
   imports each `[plugins] load` file. A `PluginConfigError` returns 2.
6. Runs the checks in `_run_checks`. It validates `--skip` and
   `[checks] disabled`, refuses to run a switched-off check by name,
   skips a check whose capability is missing (`factcheck/capabilities.py`),
   and calls each remaining check's function with `(root, cfg)`.
7. Validates each result (`_findings_of`): anything but an iterable of
   `Finding` objects returns 2. Paths are rewritten relative to the root
   (`_repo_relative`). A `NotText` stops the run at once with 2; a
   `NotAGitCheckout` prints a `skipped` line, and the run exits 2.
8. Prints every finding, then the advice lines (`see_lines` in
   `factcheck/findings.py`), then a status line, and returns 0, 1 or 2
   (the book's [Findings](../../book/src/findings.md) says what each
   means).

Findings print after every check has run, in the registry's order;
skip lines print first.

## Registration

`factcheck/registry.py` holds the check registry. The `@check` decorator
adds a function to `CHECKS`, and `registered()` returns them in run
order: checks with an `order` first, then the rest in the order they
registered. `main` looks commands up in the registry, so a registered
check is a command with no other edit.

The built-in checks register when `factcheck/checks/__init__.py` imports
them. That file also imports `factcheck/bundled/`, whose checks register
the same way but are marked `bundled` by their module path; `active()`
leaves them out unless `[plugins] bundled` lists them.
`factcheck/bundled/__init__.py` also lists the config keys only a
bundled plugin reads, so a config that sets one while the plugin is off
fails instead of checking less.

Fixers register separately, with `@fixer` from `factcheck/fixers.py`,
next to the check they repair, because a fixer rewrites files and
`check` must never run one.

## Reading markdown

`factcheck/mdcore/` is the one definition of the markdown rules the
checks share:

- `fences.py` decides which lines are inside a fenced code block,
  following CommonMark's line rules.
- `links.py` finds link targets outside code (`prose` blanks fences and
  code spans) and splits a destination from its title.
- `headings.py` lists a page's headings, and `slugs.py` turns a heading
  into the anchor GitHub gives it.

A check that reads markdown goes through these modules instead of
writing its own regular expression for a fence or a link. The
[design notes](design-notes.md#design-notes-worth-keeping) say why: the tool factcheck replaced had
several definitions of a fence that disagreed.

## Reading the repository

- `Config.scope` (`factcheck/config.py`) returns a scope's files: sorted,
  without symlinks and without anything under `.git`. Every check that
  reads a scope's files does so through this method, so no check can
  read a page twice through a symlink to it. A check that globs a
  directory itself (`docrefs`, `rules`, `skill-files`, `lessons-index`,
  `counts`) drops symlinks the same way with `config.without_symlinks`. Checks that read all git-tracked
  files use `gitfiles` instead.
- `factcheck/gitfiles.py` lists git-tracked files. A check that calls it
  outside a git checkout raises `NotAGitCheckout`, which the run reports
  as a check that could not run.
- `factcheck/textfile.py` (`read_text`) reads a file as UTF-8 and raises
  `NotText`, naming the file, when it is not.
- `factcheck/globs.py` is the one glob translation, used by scopes,
  rule files and every check that matches a path glob.

## Generated regions, pins and blocks

- `factcheck/genregions.py` registers generated regions and renders
  them. The `generated` check compares each region with its rendering,
  and the `fix-generated` fixer rewrites it.
- `factcheck/pins.py` resolves a pin selector (a line, a `start`/`end`
  pair, a heading or a block) to a region of a file. The `pins` and
  `mirrors` checks use it.
- `factcheck/markers.py` parses marked blocks, the regions between
  `block:name` marker comments, for pins, mirrors and the block library.

## Where the tests are

Most checks have a test file `tests/test_<module>.py` (the `generated`
check's tests are in `tests/test_genregions.py`) that builds a small
repository in a temporary directory and breaks one thing per test. `factcheck/testing.py` holds the helpers those tests use; it
is public API, because consumers' plugin tests import it. `scripts/check`
runs the whole suite, one process per test file, through
`tests/run_parallel.py`.

See also: [adding a check](adding-a-check.md) ·
[maintaining the book](maintaining-the-book.md) ·
[internals index](00-INDEX.md)

# How a run works in the code

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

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
2. Resolves the root: `--root`, the positional argument after a check
   name, or the current directory.
3. Loads the config with `config.load` (`factcheck/config.py`). A
   `ConfigError`, such as text that is not TOML, returns 2.
4. Dispatches a fixer (`factcheck/fixers.py`) or a pin tool
   (`pin-gen`, `pin-show`) if the command names one. Neither needs
   plugins, so both run before plugins load.
5. Loads the plugins with `plugins.load` (`factcheck/plugins.py`):
   `[plugins] paths` go on `sys.path`, each `[plugins] load` file is
   imported, and each `[plugins] bundled` name is validated against the
   bundled checks.
6. Runs the checks in `_run_checks`. It validates `--skip` and
   `[checks] disabled`, refuses to run a switched-off check by name,
   skips a check whose capability is missing (`factcheck/capabilities.py`),
   and calls each remaining check's function with `(root, cfg)`.
7. Validates each result (`_findings_of`): anything but an iterable of
   `Finding` objects returns 2. Paths are rewritten relative to the root
   (`_repo_relative`).
8. Prints every finding, then the advice lines (`see_lines` in
   `factcheck/findings.py`), then a status line, and returns 0, 1 or 2.

Findings are printed after every check has run, not as each check
finishes, so the output order is the registry's order.

## Registration

`factcheck/registry.py` holds the check registry. The `@check` decorator
adds a function to `CHECKS`, and `registered()` returns them in run
order: checks with an `order` first, then the rest in the order they
registered. The command table is the registry, so a registered check is
a command with no other edit.

The built-in checks register when `factcheck/checks/__init__.py` imports
them. That file also imports `factcheck/bundled/`, whose checks register
the same way but are marked `bundled` by their module path; `active()`
leaves them out unless `[plugins] bundled` lists them.
`factcheck/bundled/__init__.py` also lists the config keys only a
bundled plugin reads, so a config that sets one while the plugin is off
fails instead of checking less.

Fixers register separately, with `@fixer` in `factcheck/fixers.py`,
because a fixer rewrites files and `check` must never run one.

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
writing its own regular expression for a fence or a link. The README's
"Design notes worth keeping" says why: the tool factcheck replaced had
several definitions of a fence that disagreed.

## Reading the repository

- `Config.scope` (`factcheck/config.py`) returns a scope's files: sorted,
  without symlinks and without anything under `.git`. Every check reads
  files this way, so no check can bring back the double-counting of a
  symlinked page.
- `factcheck/gitfiles.py` lists git-tracked files. A check that calls it
  outside a git checkout raises `NotAGitCheckout`, which the run reports
  as a check that could not run.
- `factcheck/textfile.py` (`read_text`) reads a file as UTF-8 and raises
  `NotText`, naming the file, when it is not.
- `factcheck/globs.py` is the one glob translation, used by scopes and
  by rule files.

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

Each check has a test file under `tests/`, named after the check, that
builds a small repository in a temporary directory and breaks one thing
per test. `factcheck/testing.py` holds the helpers those tests use; it
is public API, because consumers' plugin tests import it. `scripts/check`
runs the whole suite, one process per test file, through
`tests/run_parallel.py`.

See also: [adding a check](adding-a-check.md) ·
[maintaining the book](maintaining-the-book.md) ·
[internals index](00-INDEX.md)

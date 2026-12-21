# How a run works

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This chapter explains the terms factcheck's output and config use. Each
section ends with a link to the README section that lists every option.

## A run, from start to finish

`factcheck check` does the same steps in the same order every time:

1. It finds the repository root: the current directory, or the path
   given with `--root`.
2. It reads the config file, `.agents/factcheck` under the root, or the
   file given with `--config`. With no config file, every setting has a
   default.
3. It loads the plugins the config lists under `[plugins] load`.
4. It runs every check that is turned on, in a fixed order.
5. It prints the findings, one line each, then one advice line for each
   kind of finding.
6. It exits with status 0, 1 or 2.

`factcheck <check-name>`, such as `factcheck links`, runs one check
instead of all of them. `factcheck checks` lists every check, says which
bundled checks are on, and lists the fixers.

## Claims and checks

A claim is a statement in the docs that a program can test against the
repository. A link claims that its target file exists. A `#fragment`
claims that the target page has a heading with that slug. A backticked
`just build` claims that the justfile has a `build` recipe.

A check reads one kind of claim and tests each one. Most checks read
the files of one scope (see the next section) and need no other
settings. The checks fall into three groups:

- **Core checks** ship with factcheck and test facts any repository
  shares, such as whether a link resolves. `links`, `anchors` and
  `conflicts` run with no config at all. Others report nothing until the
  config gives them what they need: `paths` waits for `enable = true`,
  because some repositories keep old file names in their docs on
  purpose, and `counts` waits for the counters that say how many of
  each thing the repository has.
- **Bundled plugins** ship with factcheck but enforce one way of keeping
  docs, such as a date line under every title (`dates`) or a Contents
  list on every page (`contents`). They run only where `[plugins]
  bundled` lists them.
- **Plugins** are Python files in your own repository, for checks that
  only make sense there. `[plugins] load` lists them.

The README's [checks table](../../README.md#the-checks) and
[bundled plugins table](../../README.md#bundled-plugins) list every
check with what it tests and the settings it reads.

## Scopes

A scope is a named list of glob patterns that selects the files a check
reads. Checks ask for a scope by name, so one setting changes the files
for every check that reads that scope. Two scopes matter most:

- `docs` holds the files whose claims are checked: links, anchors,
  paths, recipe and skill mentions.
- `pages` holds the files that follow a page layout, which the bundled
  page checks enforce.

With no config, both scopes hold every markdown file in the repository.
factcheck never reads a symlink or anything under `.git`, so a
`README.md` that links to another page is not read twice.
[Quickstart](../../README.md#quickstart) in the README shows the scope
settings, including excludes.

## Findings and exit statuses

A finding is one line: a tag in capitals, the file that makes the claim,
and a message. A finding is one of two kinds:

- A **hard finding** is a claim factcheck is confident is wrong, such as
  a link to a file that does not exist. Any hard finding makes the run
  exit with status 1.
- A **REVIEW finding** comes from a heuristic that cannot be sure, such
  as a backticked name that might be a file a build creates. It starts
  with `REVIEW` and never fails a run by itself. When a run has only
  REVIEW findings, the last line of output says so.

Exit status 0 means no hard findings. Status 1 means at least one hard
finding. Status 2 means factcheck could not run as asked: an unknown
command or flag, a config file that is not valid TOML, a plugin path that
names no file, or a file a check reads that is not UTF-8 text. The message
says which. [Findings](../../README.md#findings) in the README lists every
cause.

A check that needs a program the machine lacks, such as `issue-refs`,
which calls `gh`, is skipped with a line that says so. `--skip=a,b`
leaves named checks out of one run, and `[checks] disabled` in the config
leaves them out of every run. A name that matches no check is an error in
both places, so a typo cannot skip nothing without anyone noticing.

## Fixers

A fixer rewrites files instead of reporting on them. `check` never runs
a fixer; you run one by name, on the files you name:

- `fix-refs` rewrites references to paths moved with `git mv`.
- `fix-contents` rewrites a page's `## Contents` list from its headings.
- `fix-generated` rewrites generated regions, such as a table rendered
  from a registry.
- `fix-mirrors` and `fix-blocks` copy a passage kept in one place over
  its copies.

The README's checks table lists each fixer and its arguments.

## Plugins

A plugin is a Python module that registers checks when factcheck imports
it. The `@check('name')` decorator does all the wiring: the check gets a
command of its own, a place in `check`'s run, and `--skip` support.
A plugin check returns a list of `Finding` objects, and factcheck stops
with status 2 if it returns anything else.

The modules a plugin imports from (`factcheck.findings`,
`factcheck.registry`, `factcheck.fixers`, `factcheck.mdcore` and, in
tests, `factcheck.testing`) are factcheck's public API.
[Plugins](../../README.md#plugins) in the README documents them, and the
wiki's [plugin guide](../../wiki/guides/writing-a-plugin.md) walks
through writing and testing one.

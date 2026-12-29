# How a run works

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This chapter explains the terms factcheck's output and config use. Each
section ends with a link to the reference chapter that lists every option.

## A run, from start to finish

`factcheck check` does the same steps in the same order every time:

1. It takes the repository root to be the current directory, or the
   path given with `--root`. It does not search upward for `.git`, so
   run it from the top of the repository.
2. It reads the config file, normally `.agents/factcheck` under the root,
   or the file given with `--config`.
   [Setting up factcheck](setting-up.md#scopes-and-the-config-file) lists
   the other places it looks. With no config file, every setting has a
   default.
3. It loads the plugins the config lists under `[plugins] load`.
4. It runs every check that is turned on, in a fixed order.
5. It prints the findings, one line each, followed by lines starting
   with `->` that say how to fix them. Each piece of advice prints once,
   naming every tag it covers.
6. It exits with status 0, 1 or 2.

`factcheck <check-name>`, such as `factcheck links`, runs one check
instead of all of them. `factcheck checks` lists every check, says which
bundled checks are on, and lists the fixers.

## Claims and checks

A claim is a statement in the docs that a program can test against the
repository. A link claims that its target file exists. A `#fragment`
claims that the target page has a heading whose slug (the fragment
GitHub derives from the heading's text) matches it. A backticked
`just build` claims that the justfile has a `build` recipe.

A check reads one kind of claim and tests each one. Most checks read
the files of one scope (see the next section). The checks fall into
three groups:

- **Core checks** ship with factcheck and test facts any repository
  shares, such as whether a link resolves. `links`, `anchors` and
  `conflicts` run with no config at all, and `recipes` and `skills` run
  with no config when the repository has a `justfile` or an
  `.agents/skills` directory. Others report nothing until the
  config gives them what they need: `paths` runs only with
  `enable = true`, because some repositories keep old file names in
  their docs on purpose, and `counts` needs counters that say how many
  of each thing the repository has.
- **Bundled plugins** ship with factcheck but enforce one way of keeping
  docs, such as a date line under every title (`dates`) or a Contents
  list on every page (`contents`). They run only where `[plugins]
  bundled` lists them.
- **Plugins** are Python files in your own repository, for checks that
  only make sense there. `[plugins] load` lists them.

The [checks table](checks.md) and
[bundled plugins table](bundled-plugins.md) list every check with what it tests and the settings it reads.

## Scopes

A scope is a named list of glob patterns that selects the files a check
reads. Checks ask for a scope by name, so one setting changes the files
for every check that reads that scope. Most checks read one of two scopes:

- `docs` holds the files whose claims are checked: links, anchors,
  paths, counts, recipe and skill mentions.
- `pages` holds the files that follow a page layout, such as Contents
  blocks, date lines and paired pages, which the bundled page checks
  enforce.

With no config, both scopes hold every markdown file under the root,
whether git tracks it or not, so a dependency directory such as
`node_modules` is read too unless an exclude removes it. factcheck never
reads a symlink, a file inside a symlinked directory or anything under
`.git`, so a `README.md` that is a
symlink to another page is not read twice.
[Scopes and the config file](setting-up.md#scopes-and-the-config-file)
shows the scope settings, including excludes.

## Findings and exit statuses

A finding has a tag in capitals, the file that makes the claim (with a
line number when the check has one), and a message. A finding is one of two
kinds:

- A **hard finding** reports a claim the check has found to be wrong,
  such as a link to a file that does not exist. Any hard finding makes the run
  exit with status 1.
- A **REVIEW finding** comes from a heuristic that can be wrong, such
  as a backticked name that might be a file a build creates. It prints
  `REVIEW` in place of its tag and never fails a run by itself. When a
  run has only REVIEW findings, the last line of output says so.

Exit status 0 means no hard findings. Status 1 means at least one hard
finding. Status 2 means factcheck could not run as asked: an unknown
command or flag, a config file that is not valid TOML, a plugin path that
names no file, a file a check reads that is not UTF-8 text, or a
directory that is not a git checkout. The message
says which. [Findings and exit statuses](findings.md) lists every cause.

A check that needs a program the machine lacks, such as `issue-refs`,
which calls `gh`, is skipped with a line that says so. `--skip=a,b`
leaves named checks out of one run, and `[checks] disabled` in the config
leaves them out of every run. A name that matches no check is an error in
both places, so a misspelled name is reported instead of being ignored.

## Fixers

A fixer rewrites files instead of reporting on them. `check` never runs
a fixer. You run one by name, with the arguments the
[checks table](checks.md) lists for it; most take the files to rewrite:

- `fix-refs` rewrites references to paths moved with `git mv`.
- `fix-contents` rewrites a page's `## Contents` list from its headings.
- `fix-generated` rewrites generated regions, such as a table rendered
  from a registry.
- `fix-mirrors` and `fix-portals` copy a passage kept in one place over
  its copies.

## Plugins

A plugin is a Python module that registers checks when factcheck imports
it. The `@check('name')` decorator is the only registration a check
needs. With it, the check gets a command of its own, a place in
`check`'s run, and `--skip` support.
A plugin check returns a list of `Finding` objects, and factcheck stops
with status 2 if it returns anything else.

The modules a plugin imports from (`factcheck.findings`,
`factcheck.registry`, `factcheck.fixers`, `factcheck.mdcore`,
`factcheck.textfile` and, in tests, `factcheck.testing`) are factcheck's
public API.
[Plugin API](plugin-api.md) documents them, and the
wiki's [plugin guide](../../wiki/guides/writing-a-plugin.md) walks
through writing and testing one.

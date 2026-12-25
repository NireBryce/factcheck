# Setting up factcheck

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This chapter covers installing factcheck, its commands, its config file,
and running it from a git hook and in CI. The
[walk-through](walkthrough.md) does the same on an example repository.

## Install

Install factcheck like any other Python tool. It does not need Nix. Since
it has no dependencies, this is the only step:

```sh
pipx install git+https://github.com/NireBryce/factcheck@main
# or: pip install --user git+https://github.com/NireBryce/factcheck@main
```

If you use Nix, `nix run github:NireBryce/factcheck/main -- check` runs
it without installing. Both commands name the `main` branch, which holds
the promoted, known-good versions. Keep the branch in the URL: without
it, you get `experimental`, the default branch, where new work lands
first.

The examples in this book run the installed `factcheck` command. In
a clone of this repository, `./bin/factcheck` runs the same command
with no install step.

## Commands

These are the common commands:

```sh
factcheck check                  # every check the config turns on, against the current directory
factcheck                        # the same as `factcheck check`
factcheck check /path/to/repo    # check another directory; a single check takes one too
factcheck links --root .         # one check
factcheck check --format lines   # one line per finding, in a terminal too
factcheck checks                 # list what's registered
factcheck links --help           # one command's usage and what it does
factcheck fix-contents PAGE.md   # a fixer, which edits files instead of reporting
factcheck fix-generated PAGE.md  # rewrite generated regions from their sources
factcheck fix-refs dry-run       # after `git mv`: list the references it would rewrite
factcheck fix-mirrors all        # copy every mirror's source region over its target
factcheck fix-blocks PAGE.md     # rewrite a page's blocks from the block library
factcheck pin-show               # where each configured pin resolves today
```

Fixers edit files, and checks only report. Generated
regions, mirrors, the block library and pins are ways to keep text that
appears in more than one place correct.
[Marked blocks and mirrors](blocks-mirrors-pins.md#marked-blocks-and-mirrors) and
[Pins](blocks-mirrors-pins.md#pins) explain them, and the book's chapter
[Keeping copies in step](keeping-copies-in-step.md) shows each
one on a small repository.

## What a run prints

A run exits with status 1 when any finding is a hard one. In a terminal it
groups the findings by file, and everywhere else it prints one line per
finding, as here. This run is from a repository whose
`CONTRIBUTING.md` holds a stale copy of a block from its block library <!-- path-ok: a file of the example repository, not of this one -->
(see [Marked blocks and mirrors](blocks-mirrors-pins.md#marked-blocks-and-mirrors)):

```text
$ factcheck check
BLOCK DRIFT  CONTRIBUTING.md: block 'before-push' (lines 4-4) differs from the library file, first at block line 1 column 11 (library 'Run `make test` before you push.', here 'Run `make check` before you push.'); edit the library file, then run `factcheck fix-blocks CONTRIBUTING.md`
REVIEW   docs/blocks: library block 'no-secrets' is not marked in any file of the blocks scope
$ echo $?
1
$ factcheck fix-blocks CONTRIBUTING.md
updated  CONTRIBUTING.md (before-push)
$ factcheck check
REVIEW   docs/blocks: library block 'no-secrets' is not marked in any file of the blocks scope
check: only REVIEW findings (heuristic, needs a human look) -- not failing on those alone
$ echo $?
0
```

[Findings](findings.md) explains the tags and exit statuses.

## Scopes and the config file

[How a run works](how-it-works.md#scopes) says what a scope is, what the
`docs` and `pages` scopes hold, and which files they include without a
config. The settings column of each check's row in
[The checks](checks.md) names the scope it reads. Most real repositories
set the scopes in a config file:

```toml
# .agents/factcheck
[scopes]
docs = ["docs/**/*.md", "README.md", "CONTRIBUTING.md"]
pages = ["docs/**/*.md"]
# remove paths from every scope; `<scope>-exclude` removes them from one:
exclude = ["**/generated/**"]

[recipes]
justfile = "Justfile"

[checks]
# turning a check off is recorded here; a name that matches no check
# is an error, as it is for --skip
disabled = []

[plugins]
bundled = ["contents", "dates"]   # bundled plugins to turn on
load = ["plugins/my-checks.py"]
```

The config file is `<root>/.agents/factcheck`, written in TOML, which
Python's standard library reads, so the config adds no dependency.
`--config PATH` reads a config kept somewhere else instead, such as
outside the repository being checked.

Without `--config`, factcheck uses the first of these that is a file under
the root, and ignores the others:

1. `.agents/factcheck`
2. `.agents/.factcheck`
3. a file named `factcheck` or `.factcheck`, in that order, in the
   directory `.agents/factcheck/`, then `.agents/.factcheck/`, then
   `factcheck/`, then `.factcheck/`
4. `factcheck.toml`, the original location <!-- path-ok: the legacy name, the sentence is about it -->

Scope patterns and excludes are globs: `**/` matches any number of directories, `*` and `?` match
within one path segment, `{a,b}` matches either alternative, and square
brackets are matched literally.

Plugins are turned on and off only in this file. A plugin module runs
only when `[plugins] load` lists it, and a bundled plugin only when
`[plugins] bundled` lists it, so removing it from the list turns it
off. `[checks] disabled` and `--skip` can still leave a loaded check
out of a run.

## Pin a revision and run it automatically

Pin factcheck to one commit, so a change merged here reaches your
repository only when you move the pin. Name the commit in the install
URL:

```sh
pipx install git+https://github.com/NireBryce/factcheck@<commit>
```

If your repository is a Nix flake, you can add factcheck as an input
instead; `flake.lock` records the commit, and `nix flake update factcheck`
moves it:

```nix
inputs.factcheck = {
  url = "github:NireBryce/factcheck/main";
  inputs.nixpkgs.follows = "nixpkgs";
};
# the command is factcheck.packages.${system}.default
```

To run the checks before every commit, call factcheck from a git hook.
A hook runs at the top of the working tree, so `check` needs no
`--root`. Save this as `.githooks/pre-commit`, make it executable, and <!-- path-ok: a file in the consuming repository -->
turn it on with `git config core.hooksPath .githooks`:

```sh
#!/bin/sh
exec factcheck check
```

In GitHub Actions, install the pinned commit and run `check`. Fetch the
full history, because some checks read when files last changed:

```yaml
jobs:
  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v7
        with:
          python-version: '3.11'
      - run: pip install git+https://github.com/NireBryce/factcheck@<commit>
      - run: factcheck check
```

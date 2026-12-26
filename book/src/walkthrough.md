# A walk-through

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This chapter builds a small repository of markdown pages, breaks
its docs the way a rename does, and uses factcheck to find and fix each
break. It then adds a config file, a plugin of your own and a git hook
that runs factcheck before every commit.

Run the commands in an empty directory. In a block, each line that
starts with `$` is a command, and the lines under it, up to the next
`$`, are the output it prints. A block with no `$` lines is the content
of a file: write it at the path the sentence above the block names.

The test suite runs this chapter, command by command
(`tests/test_book_walkthrough.py`), so the output shown is the output
the current factcheck prints. An HTML comment before each block tells the
test what the block is; the rendered page does not show it.

## Install factcheck

factcheck needs Python 3.11 or newer and git, and has no Python
dependencies. Install it with pipx, or with pip if you don't use pipx:

```sh
pipx install git+https://github.com/NireBryce/factcheck@main
```

If you use Nix, `nix run github:NireBryce/factcheck/main -- check` runs
it without installing. The pipx and Nix commands both use `main`, the
branch that holds the tested releases. In a clone of the factcheck
repository, `bin/factcheck` runs the same command with no install
step.

## Make a repository to check

Create the repository:

<!-- walkthrough: run -->
```console
$ git init -q demo
$ cd demo
$ mkdir docs
```

Write three pages. The README links to the install page, and to one
heading on it. Save this as `README.md`:

<!-- walkthrough: file README.md -->
```md
# demo

Install the tool as [the install guide](docs/install.md#requirements)
describes, then read [usage](docs/usage.md).
```

Save this as `docs/install.md`: <!-- path-ok: a file of the walk-through's repository -->

<!-- walkthrough: file docs/install.md -->
```md
# Installing

## Requirements

Python 3.11 or newer.
```

Save this as `docs/usage.md`: <!-- path-ok: a file of the walk-through's repository -->

<!-- walkthrough: file docs/usage.md -->
```md
# Usage

Run `scripts/build.sh` to build the site.
```

Commit them, and run factcheck:

<!-- walkthrough: run -->
```console
$ git add -A
$ git commit -qm "docs: first pages"
$ factcheck check
check: no findings
$ echo $?
0
```

`factcheck check` runs every check that is turned on, over the current
directory. With no config file, it reads every markdown file under the
current directory. Both links resolve, so it finds nothing and exits with
status 0.

This book shows the output that a script or a CI log gets, with one line
per finding. When you run factcheck in a terminal, it groups the findings
by file instead. To see the lines shown here, add `--format lines`.

## Break the docs

Rename the usage page, and reword the heading the README links to:

<!-- walkthrough: run -->
```console
$ git mv docs/usage.md docs/running.md
```

<!-- walkthrough: file docs/install.md -->
```md
# Installing

## Before you install

Python 3.11 or newer.
```

Git accepts both changes without an error, and the pages still render.
A reader who follows either link from the README now lands on a missing
page or at the top of the install page. factcheck reports both links:

<!-- walkthrough: run -->
```console
$ factcheck check
BROKEN LINK  README.md:4: (docs/usage.md) -> docs/usage.md does not exist
BROKEN ANCHOR  README.md:3: (docs/install.md#requirements) -> docs/install.md has no heading matching #requirements
  -> BROKEN LINK / BROKEN ANCHOR: see a rename left a reference behind: fix the link or restore the target
$ echo $?
1
```

Each finding is one line: a tag, the file and line that make the claim, and
what is wrong with it. The `links` check reported the first and the `anchors`
check the second. The line that starts with `->` is advice. It is
printed once for each piece of advice, after the findings, and lists the
tags it applies to; here both findings share one. Exit status 1 means
at least one finding is a hard finding: a claim the check has found to
be wrong.

In a terminal, the same run prints the findings by file, in color.
`--format grouped` selects that layout anywhere:

<!-- walkthrough: run -->
```console
$ factcheck check --format grouped
README.md
  line 3  BROKEN ANCHOR  (docs/install.md#requirements) -> docs/install.md has
                         no heading matching #requirements
  line 4  BROKEN LINK    (docs/usage.md) -> docs/usage.md does not exist

How to fix
  BROKEN LINK, BROKEN ANCHOR: a rename left a reference behind: fix the link or
    restore the target

Failed: 2 findings in 1 file
```

## Fix the breaks

For a file moved with `git mv`, the `fix-refs` fixer rewrites every
reference to the old path. A fixer edits files; a check only reports.
`dry-run` lists what it would change, and `apply` changes it:

<!-- walkthrough: run -->
```console
$ factcheck fix-refs dry-run
fix-refs: would rewrite 1 file(s); 1 renamed path(s), 0 whole-directory move(s)
  README.md
$ factcheck fix-refs apply
fix-refs: rewrote 1 file(s); 1 renamed path(s), 0 whole-directory move(s)
$ factcheck check
BROKEN ANCHOR  README.md:3: (docs/install.md#requirements) -> docs/install.md has no heading matching #requirements
  -> BROKEN ANCHOR: see a rename left a reference behind: fix the link or restore the target
```

No fixer handles a reworded heading, because only a person can say
which heading the link should now point at. Edit the README by hand. The fragment for "Before you install" is
`#before-you-install`. GitHub makes a heading's fragment, called its
slug, by lowercasing the heading, dropping most punctuation and turning
spaces into hyphens:

<!-- walkthrough: file README.md -->
```md
# demo

Install the tool as [the install guide](docs/install.md#before-you-install)
describes, then read [usage](docs/running.md).
```

<!-- walkthrough: run -->
```console
$ factcheck check
check: no findings
$ git add -A
$ git commit -qm "docs: rename the usage page"
```

## Add a config file

Without a config, factcheck reads every markdown file and runs only the
checks that need no settings. A config file says which files to read and
turns on the checks that are off by default. It lives at
`.agents/factcheck` and is written in TOML.

Write this config:

<!-- walkthrough: run -->
```console
$ mkdir .agents
```

<!-- walkthrough: file .agents/factcheck -->
```toml
[scopes]
docs = ["README.md", "docs/**/*.md"]
pages = ["docs/**/*.md"]

[paths]
enable = true

[plugins]
bundled = ["dates"]
```

A scope is a named set of files. Most checks read `docs`, the files
whose claims are checked. The checks that enforce a page layout read
`pages`. `[paths] enable` turns on the `paths` check, which reports a
backticked file name that git does not track. `[plugins] bundled` turns
on `dates`, a bundled plugin: a check that ships with factcheck but runs
only where a config lists it, because it enforces one way of keeping
docs. `dates` requires a `_Last modified:` line under every page's
title.

<!-- walkthrough: run -->
```console
$ factcheck check
REVIEW   docs/running.md:3: `scripts/build.sh` names no tracked file
MISSING LAST-MODIFIED  docs/install.md: no `_Last modified: YYYY-MM-DD_` line right after the title
MISSING LAST-MODIFIED  docs/running.md: no `_Last modified: YYYY-MM-DD_` line right after the title
  -> STALE PATH: see a backticked name that resolves to no tracked file: a stale reference after a rename, or a deliberate historical name (mark it <!-- path-ok: reason -->)
$ echo $?
1
```

The first line is a REVIEW finding. The `paths` check cannot tell a
stale name from one that is meant not to exist, such as the name of a
file that a build creates, so its finding marks the line for a person
to check and does not fail the run. A REVIEW finding prints `REVIEW` where a hard finding prints its
tag, so the advice line names it by its tag, `STALE PATH`. The two
`MISSING LAST-MODIFIED` findings are hard, so the run fails. Add the
date line to both pages:

<!-- walkthrough: file docs/install.md -->
```md
# Installing

_Last modified: 2026-01-15_

## Before you install

Python 3.11 or newer.
```

<!-- walkthrough: file docs/running.md -->
```md
# Usage

_Last modified: 2026-01-15_

Run `scripts/build.sh` to build the site.
```

<!-- walkthrough: run -->
```console
$ factcheck check
REVIEW   docs/running.md:5: `scripts/build.sh` names no tracked file
  -> STALE PATH: see a backticked name that resolves to no tracked file: a stale reference after a rename, or a deliberate historical name (mark it <!-- path-ok: reason -->)
check: only REVIEW findings (heuristic, needs a human look) -- not failing on those alone
$ echo $?
0
```

Only the REVIEW finding is left, and the run passes. The last line
says that REVIEW findings were present, so a passing run with REVIEW
findings is not mistaken for a clean one. If `docs/running.md` should <!-- path-ok: a file of the walk-through's repository -->
name a file that exists, correct the name on line 5, the line the
finding names. If the file is meant not to be in git, such as one a
build creates, add `<!-- path-ok: reason -->` to that line with the
reason written out. This walk-through leaves the finding in place.

## Write a plugin

A check that only makes sense for your repository goes in a plugin: a
Python file in your repository that registers the check when factcheck
loads it. This one reports a line containing `TODO` in any file of the
`docs` scope:

<!-- walkthrough: run -->
```console
$ mkdir plugins
```

<!-- walkthrough: file plugins/todo.py -->
```python
from factcheck.findings import Finding
from factcheck.registry import check
from factcheck.textfile import read_text


@check('todo')
def check_todo(root, cfg):
    findings = []
    for path in cfg.scope('docs'):
        for number, line in enumerate(read_text(path).splitlines(), 1):
            if 'TODO' in line:
                findings.append(Finding('TODO', f'{path}:{number}',
                                        'an unfinished sentence was committed'))
    return findings
```

`@check('todo')` registers the function as the check `todo`. A check
receives the repository root and the config, and returns a list of
`Finding` objects; an empty list means it found nothing.
`Finding(tag, location, message)` takes the tag printed at the start of
the line, the file (here with its line number) and the message. List the
file under `[plugins] load` in the config:

<!-- walkthrough: file .agents/factcheck -->
```toml
[scopes]
docs = ["README.md", "docs/**/*.md"]
pages = ["docs/**/*.md"]

[paths]
enable = true

[plugins]
bundled = ["dates"]
load = ["plugins/todo.py"]
```

Leave a `TODO` in `docs/running.md`, and run the new check by its name: <!-- path-ok: a file of the walk-through's repository -->

<!-- walkthrough: file docs/running.md -->
```md
# Usage

_Last modified: 2026-01-15_

Run `scripts/build.sh` to build the site.

TODO: say where the site is written to.
```

<!-- walkthrough: run -->
```console
$ factcheck todo
TODO  docs/running.md:7: an unfinished sentence was committed
$ echo $?
1
```

The decorator was the only registration the check needed. It is now
part of `factcheck check`, it has its own command, and `--skip=todo` leaves it
out of a run. Before relying on a check of your own, write a test that
gives it the case it exists to catch; the wiki's
[plugin guide](../../wiki/guides/writing-a-plugin.md) shows how.

## Run factcheck before every commit

A git hook runs factcheck before each commit, so git refuses a commit
that leaves a claim wrong. Save this as `.githooks/pre-commit`:

<!-- walkthrough: run -->
```console
$ mkdir .githooks
```

<!-- walkthrough: file .githooks/pre-commit -->
```sh
#!/bin/sh
exec factcheck check
```

Make it executable, turn the hooks directory on, and try to commit the
page that still has its `TODO`:

<!-- walkthrough: run -->
```console
$ chmod +x .githooks/pre-commit
$ git config core.hooksPath .githooks
$ git add -A
$ git commit -qm "docs: add the todo check"
REVIEW   docs/running.md:5: `scripts/build.sh` names no tracked file
TODO  docs/running.md:7: an unfinished sentence was committed
  -> STALE PATH: see a backticked name that resolves to no tracked file: a stale reference after a rename, or a deliberate historical name (mark it <!-- path-ok: reason -->)
$ echo $?
1
```

The hook failed, so git made no commit. Finish the sentence, and the
commit goes through:

<!-- walkthrough: file docs/running.md -->
```md
# Usage

_Last modified: 2026-01-15_

Run `scripts/build.sh` to build the site. It writes the site to
`public/`.
```

<!-- walkthrough: run -->
```console
$ git add -A
$ git commit -qm "docs: add the todo check"
REVIEW   docs/running.md:5: `scripts/build.sh` names no tracked file
  -> STALE PATH: see a backticked name that resolves to no tracked file: a stale reference after a rename, or a deliberate historical name (mark it <!-- path-ok: reason -->)
check: only REVIEW findings (heuristic, needs a human look) -- not failing on those alone
$ echo $?
0
```

## What the walk-through showed

- `factcheck check` with no config runs the checks that need no
  settings, such as `links` and `anchors`, over every markdown file.
- A fixer such as `fix-refs` repairs what it can work out; the rest is
  fixed by hand.
- The config chooses the files (scopes) and turns on the checks that are
  off by default.
- A REVIEW finding marks a line for a person to check and never fails a
  run by itself.
- A plugin adds a check of your own with one decorator.
- A git hook refuses a commit that leaves a claim wrong.

[How a run works](how-it-works.md) explains each of these terms. To run
factcheck in CI as well, see
[Pin a revision and run it automatically](setting-up.md#pin-a-revision-and-run-it-automatically).

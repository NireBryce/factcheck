# Developing factcheck

_Last modified: 2026-12-25_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists the commands for working on factcheck itself and says what
CI and the git hooks run.

## Contents

- [Commands and checks](#commands-and-checks)
## Commands and checks

```sh
scripts/check                 # the tests, the short-names check, the registry listing, and the self-check
python3 tests/run_parallel.py # the tests alone, one process per test file (TEST_JOBS sets how many at once)
bin/factcheck-test            # the same tests; with arguments, one serial `unittest discover` run
nix develop                   # optional, needs Nix: a shell with Python 3.11, the oldest supported version, plus git, gh and jq
```

Only `nix develop` needs Nix. The other commands run in any clone with
Python 3.11 or newer and git.

Installing factcheck from its Nix flake also puts `factcheck-test` on
`PATH`. An install with pipx or pip does not include it. The
command runs factcheck's own test suite against the installed copy. A repository that uses factcheck as a flake input can
run `factcheck-test` to confirm that the pinned factcheck passes its
tests when built with that repository's nixpkgs. With arguments, it
passes them to one serial `unittest discover` run.

The short-names check (`scripts/short_names.py check`) fails on a
one-character variable name in a Python file. The script's docstring
describes the baseline for files that still have such names, the rule for
changed lines, and the comment that exempts a line.

CI runs exactly that script on Python 3.11, 3.13 and 3.14. It also
installs the package with `pip install .` and runs the installed
command over this repository, so a subpackage left out of the build
fails in CI. The `trailers` job checks that a PR's commits carry the
standard agent trailer, and that the body of a PR with an agent's commit
has the LLM disclosure line (`scripts/check_disclosure.py`). It runs again
when the body is edited. A separate workflow builds the book with mdBook and publishes
it from `main`. CI installs no dependencies, because there are none.
`git config core.hooksPath .githooks` enables the local git hooks: they
fix the commit trailer and reject a commit message containing a text
face when you commit, regenerate the wiki's
recent-pages tables when a wiki page is staged, and run `scripts/check`
before a push.

Coding agents working here start at [AGENTS.md](../../AGENTS.md)
(`CLAUDE.md` is a symlink to it). Human contributors can start at
[working in this repo](working-in-this-repo.md), which gives the
procedures step by step, and read `AGENTS.md` for the rules. The procedures for landing a change, reviewing one, and
writing docs that stay accurate are skills under `.agents/skills/`.
Longer notes, the wiki's style guide and a glossary of terms used in
this repository are in [wiki/00-INDEX.md](../00-INDEX.md); the
[internals](00-INDEX.md) pages follow a run through the
code and give the steps for adding a check.

See also: [internals index](00-INDEX.md)

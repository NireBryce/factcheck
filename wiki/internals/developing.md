# Developing factcheck

_Last modified: 2026-12-23_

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
nix develop                   # a shell with Python 3.11, the oldest supported version, plus git, gh and jq
```

Installing factcheck from the nix flake also installs a second command,
`factcheck-test`, which runs factcheck's own test suite against the
installed copy. A repository that uses factcheck as a flake input can
run `factcheck-test` to confirm that the pinned factcheck passes its
tests when built with that repository's nixpkgs. With arguments, it
passes them to one serial `unittest discover` run.

The short-names check (`scripts/short_names.py check`) fails on a
one-character variable name in a Python file the baseline does not list,
and on a baselined file whose count differs from its baseline (a lower
count means running `short_names.py update`). It also fails on a
one-character name on any line the branch adds or changes against
`origin/experimental`, uncommitted edits included; `--base REF` names another
base. In a clone without the base ref it says it skipped that rule and
checks only the counts. A name that has to stay one character takes a
trailing `# short-name: ok` comment.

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

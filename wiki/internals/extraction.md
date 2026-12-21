# Extraction: how checks and tooling move between repositories

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

factcheck was extracted from nixos-configs, a NixOS configuration
repository, where it began as `check_docs.py`, a checker that lived inside <!-- path-ok: the ancestor checker, in another repo -->
the repository it checked. Code and conventions still move between the
two. This page says which way each kind moves, what makes something fit
for factcheck, and how to move a check without losing what it caught.
The README's [Provenance](../../README.md#provenance-parity-with-check_docspy)
section records where each original check went and how the switch was
verified; this page does not repeat it.

## Contents

- [Which way things move](#which-way-things-move)
- [What makes a check fit for factcheck](#what-makes-a-check-fit-for-factcheck)
- [Moving a check](#moving-a-check)
- [Tooling that moves the other way](#tooling-that-moves-the-other-way)
## Which way things move

- **Checks: from a consumer into factcheck.** A check starts as a plugin
  in the repository that needs it. It moves into factcheck when other
  repositories could use it, as a core check if it tests a fact every
  repository shares, or as a bundled plugin if it enforces one way of
  keeping docs. The check's docstring names where it came from
  ("Generalized from", "Adapted from", "Ported from").
- **Agent tooling: from nixos-configs into factcheck.** factcheck's
  skills, git hooks, `scripts/ship.py`, `scripts/worktree.py` and the
  wiki's scripts are adapted from nixos-configs' versions of the same
  names. Skill `port` is the procedure: it classifies each file as
  verbatim, adapted or skipped, and replaces the source's names and
  defaults with this repository's.
- **Releases: from factcheck into consumers.** A consumer pins one
  factcheck commit and takes changes only when it moves the pin
  ([rolling out factcheck](../guides/rolling-out-factcheck.md#moving-the-pin)).
  nixos-configs pins it as a flake input and keeps its own checks in its
  `tools/docchecks/`.

nixos-configs records what might move before anyone moves it. Its skills
`extract-agent-tooling` and `extract-agent-tooling-all` write one
file per candidate under `_loose-ends/extraction-candidates/` in that
repository, each naming the general idea, what a general version would
have to drop, and the evidence that it works. Several candidates there
depend on factcheck's `generated` check or plugin API. A candidate is a
proposal: nothing is copied into factcheck until someone asks for that
change here.

## What makes a check fit for factcheck

Restate the check's purpose with every name from its home repository
removed: hostnames, paths, page names, the project's own commands. If
the sentence is still true and still useful, the check is a candidate.
"A link to a markdown file resolves to a real file" passes. "Every host
in `hosts.nix` is listed in the fleet page" does not, until it becomes <!-- path-ok: an example of a repository-specific claim -->
"a count claimed in prose matches a count a plugin supplies", which is
the `counts` check plus a counter that stays a plugin.

A check that passes this test can still enforce a convention only some
repositories follow, such as a date line under every title. Those
become bundled plugins, off until a config turns them on. The page
checks `contents`, `dates` and `siblings` started in factcheck's
core and became bundled plugins on 2026-12-12, after repositories that
keep docs another way got a finding on every page.

Some code stays in its home repository even though it is general. The
lessons-map half of nixos-configs' lessons check is kept there because
three of that repository's tools import one shared module for its glob
rules, and a copy here would let them disagree.

## Moving a check

1. **Make every repository-specific value a config key**, with the home
   repository's value as the default, and say in the docstring where the
   default came from.
2. **Copy the fixture inputs from the home repository's real docs**, and
   add a fixture test for each case the plugin's tests covered.
3. **Prove parity on the home repository.** Run the plugin and the new
   check over the same checkout and compare the findings line by line.
   Then plant one known defect per check in a throwaway copy and confirm
   both report every one. A clean run on a clean tree cannot show that
   the new check still finds anything. nixos-configs' skill
   `planted-defects` is the procedure.
4. **Land the check here, then remove the plugin there** in the change
   that moves the consumer's pin, so no commit of the consumer runs
   both or neither.
5. **Keep a snapshot only if it teaches something.**
   `examples/nixos-plugins/` keeps the versions some of nixos-configs'
   plugins started from, as worked examples of plugins that read a
   repository's own files. They are not kept in step with the live
   versions, and `examples/nixos-configs.toml` is a config from the
   same time.

[Adding a check](adding-a-check.md) covers the rest of the steps for a
new check in factcheck.

## Tooling that moves the other way

A fix made here to a file that came from nixos-configs, such as a skill
or `scripts/ship.py`, does not reach nixos-configs by itself. Name the
change in the PR body, so that the next port in either direction can
carry it. Skill `port` reads both sides before writing, which is when a
difference between them is noticed.

See also: [how a run works](how-a-run-works.md) ·
[internals index](00-INDEX.md)

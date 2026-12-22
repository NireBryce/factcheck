# Moving a plugin into factcheck

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

A check usually starts as a plugin in the repository that needs it
([writing a plugin](writing-a-plugin.md)). Some plugins turn out to
test something other repositories have too. This page says how to tell
whether yours does, which kind of check it becomes in factcheck, and
how to move it without losing a finding it used to report.

## Contents

- [Decide whether the check is general](#decide-whether-the-check-is-general)
- [Core check or bundled plugin](#core-check-or-bundled-plugin)
- [Move it in steps](#move-it-in-steps)
- [Where factcheck's own checks came from](#where-factchecks-own-checks-came-from)

## Decide whether the check is general

Restate the check's purpose with every name from your repository
removed: hostnames, paths, page names, your project's own commands. If
the sentence is still true and still useful, the check may belong in
factcheck.

- "A link to a markdown file resolves to a real file" passes.
- "Every host in the roster file is listed on the fleet page" does not.
  It becomes general only when split: "a count claimed in prose matches
  a count something supplies" is the `counts` check, and the code that
  counts your hosts stays a plugin in your repository.

Splitting a check this way is the usual result. The part that reads
your repository's own files stays a plugin; the part that compares
prose with a fact moves.

Keep a check in your repository, even a general one, when other tools
there share its code. A copy in factcheck would let the two disagree.

## Core check or bundled plugin

- **A core check** tests a fact every repository shares, such as a link,
  an anchor or a backticked path. It is on in every repository without
  being listed in the config, though some core checks need config keys
  before they report anything.
- **A bundled plugin** enforces one way of keeping docs, such as a date
  line under every title. It ships with factcheck but runs only where a
  config lists it under `[plugins] bundled`.

When unsure, choose a bundled plugin. A core check that enforces a
convention reports a finding on every page of a repository that keeps
docs another way; factcheck's own `contents`, `dates` and `siblings`
checks were moved from core to bundled plugins for that reason.

## Move it in steps

1. **Make every value from your repository a config key.** Your
   repository's value can stay as the default, provided a config can
   override it, and the check declares the keys it reads with `reads=`.
   Say in the docstring where the check came from.
2. **Copy the fixture inputs from your real docs.** Port each case your
   plugin's tests covered to a fixture test in factcheck, plus one test
   showing the check reports the case it was written for.
3. **Show parity on your repository.** Run your plugin and the new check
   over the same checkout and compare the findings line by line. While
   both exist, give your plugin's check a different name from the new
   check (for example `roster-old`): the registry refuses two functions
   under one name and stops the run with `AssertionError: check 'roster'
   registered twice`. Then, in a throwaway copy, introduce one error for
   each tag the check reports, and confirm both report each one. A clean run on a clean tree cannot show that
   the new check still finds anything.
4. **Propose it.** Open an issue or a PR in factcheck's repository with
   the check, its tests and the parity results.
   [Adding a check](../internals/adding-a-check.md) gives the steps a
   PR follows.
5. **Remove the plugin when you move the pin.** Once the check is
   promoted to factcheck's `main`, move your repository's pin to a commit
   that has it and delete your plugin in the same commit, so that no commit of
   your repository runs both checks or neither. In that commit, also
   move the plugin's settings to the new check's config keys, and if the
   check is a bundled plugin, add its name to `[plugins] bundled`. A
   config that sets a bundled plugin's keys while the plugin is off
   stops the run with exit status 2.

## Where factcheck's own checks came from

factcheck's first checks were moved this way out of nixos-configs, the
repository it was extracted from. Some checks' docstrings name where
they came from ("Generalized from", "Adapted from", "Ported from"), and
the README's [Provenance](../../README.md#provenance-parity-with-check_docspy)
section records how the parity of the first move was verified.
`examples/nixos-plugins/` keeps the plugin versions that stayed in
nixos-configs at that time, as worked examples of plugins that read a
repository's own files.

See also: [writing a plugin](writing-a-plugin.md) ·
[guides index](00-INDEX.md)

# Design notes and provenance

_Last modified: 2026-12-24_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page records design decisions that were made after a bug, and where
factcheck came from. Read the design notes before changing how scopes,
code fences or heading slugs work.

## Contents

- [Design notes worth keeping](#design-notes-worth-keeping)
- [Provenance: parity with check_docs.py](#provenance-parity-with-check_docspy)
## Design notes worth keeping

Each of these notes records a decision made after a bug.

- **Scopes never include symlinks.** Symlinked files, such as a
  `README.md` that points at an index page, would otherwise be counted
  twice and could be taken for a page and its sibling. One function
  (`Config.scope`) walks the document tree and makes this decision for
  every scope, and a check that globs a directory itself, such as the
  skills or rules directory, filters the result through
  `config.without_symlinks`, which applies the same rule.
- **There is one definition of a code fence** (`mdcore.fences`,
  following CommonMark's line rules). Every check that needs to know
  whether a line is inside a fence uses it, so no two checks disagree
  about that; the scripts
  factcheck replaced had six definitions.
- **Heading slugs follow GitHub's renderer**, as observed by testing
  the renderer. Punctuation is removed
  without a replacement character, so a heading like
  `` `VMs/_lib/x.nix` `` becomes a slug shaped like `vms_libxnix`. <!-- path-ok: a slug example -->
  Repeated headings get `-1`, `-2` suffixes counted over every heading
  in the document in order, not only the ones a link points at.
- **Each check is added with a test of the case it catches.** A check
  that can detect nothing also passes every run, so the test, in the
  same change, shows that the check reports its case.


## Provenance: parity with check_docs.py

This section records where factcheck came from; using factcheck does
not need it. factcheck is a generalized version of
`check_docs.py`, a checker that <!-- path-ok: the ancestor checker, in another repo -->
lived inside the NixOS repository it checked. That repository switched
to factcheck on 2026-10-30. Before the switch, every check it had was
assigned a new home, so that none would be lost:

| check_docs.py check | home |
|---|---|
| links, anchors, recipes, skills, docrefs, counts, skill-files, rules, summaries, generated, and gen-contents as the fixer `fix-contents` (which lives beside the bundled `contents` check and is always available) | **in factcheck's core** |
| contents, dates, siblings | **bundled plugins** in factcheck, which that repository turns on in its config (in the core until 2026-12-12) |
| lessons, the part that reads the numbered lessons index | **a bundled plugin** in factcheck as `lessons-index`, once it no longer depended on that repository (an example plugin at first, then in the core until 2026-12-12) |
| imports/table (and its static tree reading), secrets, routes, the instances of generated regions | **plugins in that repository** since the switch (its `tools/docchecks/`, loaded by its own `factcheck.toml`). <!-- path-ok: that repo's own file, not ours --> `examples/nixos-plugins/` keeps the versions they started from, as worked examples, and may be behind the live ones |
| lessons, the part that reads the lessons map, a config file that says which lessons apply to which paths and commands | **kept in that repository**: three tools there import one shared module for the map's glob rules, so all three apply the same rules. A copy in factcheck would be a second set of those rules, free to differ from the first |

To verify the switch, factcheck and check_docs.py were both run on a
copy of that repository. They produced identical findings for every
check in the table above except the lessons map part, both on the
unmodified tree and on a copy with defects added on purpose, and the
generated regions rendered byte-for-byte the same (same marker lines, same tables). The
example plugins contain no facts about that repository's machines in
their code: names, routes and paths in their output come from the
configured sources at run time. The example config does contain that
repository's values; its docs domain is already public.

See also: [lessons-learned.md](lessons-learned.md) ·
[internals index](00-INDEX.md)

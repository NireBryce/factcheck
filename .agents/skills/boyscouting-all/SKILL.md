---
name: boyscouting-all
description: Sweeps the whole repo for small, local cleanups and lands them as one scoped change.
when_to_use: Asked to "boyscout the repo" or "clean up the small stuff everywhere" as a standalone task, not a fix noticed mid-task.
---

# Boyscouting, repo-wide

## Applies to

Use this when asked to "boyscout the repo" or "clean up the small stuff
everywhere": a standalone pass over files you were not editing for
another task. Do not use it for:

- a fix noticed mid-task: `boyscouting`, in that task's commit;
- reviewing a diff: `review`;
- making docs shorter: `trim-docs`;
- stale facts in docs: `wiki-sync` or `docs-audit`;
- anything with a real failure scenario: `propose-issue`.

## Why this exists

A repo-wide sweep with no scope and no bar produces a diff nobody can
review. These steps fix the scope first, hold each candidate to
`boyscouting`'s bar, and split the commits so a reviewer can revert one
kind of fix without the others.

## Relationship to `boyscouting`

The bar for what is eligible is the same. Read `boyscouting`'s "What
qualifies" and "What doesn't" first. Only the scope differs: here the
sweep is the task, so opening files you would not otherwise touch is
expected. Every change must still:

- change no behaviour, no finding a check reports, and nothing in the
  plugin API (`factcheck.findings`, `factcheck.registry`,
  `factcheck.fixers`, `factcheck.mdcore`, `factcheck.textfile`,
  `factcheck.testing`);
- create no new failure scenario;
- avoid renames made only because you would have written it differently.

The diff will not be small, so each hunk must be justifiable on its own
and quick to review.

## Steps

1. **Pin down scope.** Ask whether it is everything, one area (for
   example `factcheck/`, `tests/`, `wiki/`), or one class of fix (dead
   imports, stale comments, unused variables). One question is cheaper
   than guessing the size of the diff.
2. **Work in a worktree** (`use-a-worktree`).
3. **Search** for the shapes `boyscouting` lists: unused imports and
   variables, comments that refer to code that moved, duplicated small
   blocks, and one-character variable names (`scripts/short_names.py
   check` lists the files that still have them).
4. **Hold each candidate to the bar.** Send a real bug to
   `propose-issue` and go on to the next candidate.
5. **Make one commit per kind of cleanup**, so a reviewer can revert one
   without the others. Group only identical mechanical fixes. After
   renaming variables, run `scripts/short_names.py update` and commit
   the smaller baseline with that rename.
6. **Run `scripts/check`** on every commit, because each commit must
   pass on its own.
7. **Run `ship`**: one branch, one PR. Describe the scope and the kinds
   of fix, not just "cleanup".

## If the sweep grows

If step 5 gives more than a handful of commits, the sweep found real
work. Split it into proposals (`propose-issue` for each finding, or one
issue listing several) instead of one large branch. A full audit is not a
boyscout pass.

## See also

`boyscouting`, `propose-issue`, `use-a-worktree`, `ship`. Adapted from
nixos-configs' `boyscouting-all` skill, with its Nix tooling (statix,
deadnix, `just`) replaced by this repo's checks.

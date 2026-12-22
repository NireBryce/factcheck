---
name: docs-audit
description: Checks the claims in the README, book, AGENTS.md, skills and wiki against the code with read-only subagents, then verifies and applies the corrections.
when_to_use: Asked to audit, fact-check or verify the docs, a section of them, or find stale or wrong docs.
---

# Auditing the docs against the code

## Applies to

You are asked to check that some or all of the documentation says what
the code does. That covers `README.md`, `book/src/*.md` (the hand-written cells of the
checks tables, config keys and examples), `AGENTS.md`,
`.agents/skills/*/SKILL.md`, `.agents/rules/*.md`, `wiki/**/*.md`,
`.github/pull_request_template.md`, and the docstrings those documents
rely on. Use something else for:

| request | what to do |
|---|---|
| a doc that your own change made out of date | fix it in that change (AGENTS.md, "A change that makes the README or the book stale") |
| shorter or tighter prose | skill `trim-docs` |
| links, anchors, skill mentions, generated rows | `scripts/check` (these are checked mechanically) |
| how to write a fact so it stays accurate | skill `fact-hygiene` |

## Why passing checks are not enough

When `scripts/check` passes, it means the links resolve, the anchors
exist, the skills named are real, and the checks table matches the
registry. It says nothing about whether a hand-written cell correctly
describes what a check enforces, whether a config key is still read, or
whether a command in a skill still works. Those are what this audit
looks for (nixos-configs §1: a checker that reports success has not
been tested).

## Why the subagents only read

Subagents that only read cannot conflict over a file. Every correction
then goes through one person or agent who checks it against the source,
and a mistaken finding costs one line of triage instead of a bad edit.
Subagents do report errors that aren't there, so treat each finding as
a hypothesis until someone has read the line it cites (nixos-configs
§51).

## Steps

1. **Work in a worktree** (skill `use-a-worktree`) and keep it
   unchanged while the audit runs: commit or stash your work first,
   note the revision, and don't edit any doc while the subagents are
   reading. A doc that several subagents read (a glossary) is edited
   only after every report is in.
2. **Collect leads.** Run `scripts/check` and keep any REVIEW lines.
   `git log --since=<date> --stat -- factcheck/`, from the date of the
   last audit, shows which checks changed since then. The opt-in `drift`
   check (`[drift]` in the config) lists the docs whose cited files
   changed since the doc's date, most commits first, so the top of its
   list is where to read first. These are leads only, not findings.
3. **Divide the docs into groups.** List the docs and assign each to
   exactly one subagent, aiming for two to three thousand words per
   subagent (measured with `wc -w`). A subagent given more tends to
   check the prose against other prose instead of against the code. `book/src/checks.md` is one subagent's whole share. Give a wiki page, its
   `-for-agents` sibling and its history companion page to the same
   subagent. Give the owner of `wiki/concepts/` the relevance pass of
   skill `wiki-concepts` (`wiki/meta/scripts/concepts.py review --all`)
   instead of reading each entry's `Where` file. Leave out the generated
   regions: the `generated` check covers them, so reading them adds
   nothing.
4. **Start one subagent per group**, in the background, read-only, on a
   capable model (a weaker one tends to confirm claims by reading other
   docs). Prompt template:

   > READ-ONLY: do not modify, create or delete any file, and run no
   > state-changing git (no checkout, commit, push, stash). The repo is
   > at `<path>` on revision `<sha>`; leave it alone. Read its AGENTS.md
   > first. YOUR DOCS: `<list>`. For every checkable claim, verify it
   > against the code under `factcheck/`, `plugins/`, `scripts/` and
   > `tests/`, not against another doc. Claim types: (a) a named check,
   > fixer, config key, file, skill or section exists where stated; (b)
   > what a check enforces, when it is hard and when REVIEW, and its
   > defaults; (c) commands and flags, which you may run read-only
   > (`python3 -m factcheck <check> --root <path>`, `--help`); (d) code
   > excerpts match the file they claim to come from; (e) consistency
   > between the docs you own. When a doc and the code disagree, report
   > both with `file:line`. Do not fix anything. REPORT: (1) claims
   > checked, confirmed, with problems; (2) only the problems, each as
   > `doc:line` | the claim | verdict | evidence (`path:line` and what it
   > says) | one-sentence corrected wording; (3) every hedge or
   > "unverified" marker in your docs, and whether you could now verify
   > it; (4) what you could not read or check, and why.

5. **Run a second pass where the first was mechanical.** For a large
   group of docs that a subagent checked only for names, paths and
   counts, start fresh subagents to check behaviour: does the code do
   what the prose says?
6. **Treat the reports as data to check.** Verify yourself every finding
   that changes a rule, tells a reader to run something, is marked
   WRONG, or contradicts a skill. A finding without `path:line` evidence
   is a guess: either drop it or check it.
7. **Send each confirmed finding to where its fix belongs.**
   - The doc being checked is wrong: correct it.
   - The doc is right but a nearby docstring or comment disagrees: fix
     the docstring or comment, if it is in a file the audit is already
     changing (skill `boyscouting`); otherwise propose the fix.
   - The code has a defect (a check that can never fail, or a default
     the book promises but the code doesn't apply): use skill
     `propose-issue`. Describe the current behaviour in the doc, so the
     doc doesn't become wrong when the fix lands.
   - The repository cannot answer the question: mark the claim as
     unverified (skill `fact-hygiene`). Don't guess.
8. **Apply the corrections together**, each traceable to a line of
   source. Edit a hand-written cell of a checks table in the book in place;
   a generated cell is fixed in the registry or not at all (then run
   `python3 -m factcheck fix-generated book/src/checks.md`). For a corrected wiki
   page, update its date and its sibling (skill `wiki-sync`). Run
   `scripts/check`, commit with a `docs:` prefix, and land it with skill
   `ship` if asked to.
9. **Report** the number of claims checked by each subagent, the
   corrections made, the issues proposed, what remains unverified, and
   the rung reached: which sources were read and which commands were
   run (AGENTS.md, "Say which rung you reached").

## If something fails

- A subagent reports a problem with no `path:line` evidence: treat it as
  a guess and don't apply it (step 6).
- A subagent read more than a few thousand words and checked prose
  against prose: regroup (step 3) and run that subagent again.
- A doc changed while the subagents were reading: discard the affected
  reports and go back to step 1.
- `scripts/check` fails after the corrections: read the finding and fix
  it before committing (step 8).

## Verdicts

| verdict | meaning |
|---|---|
| CONFIRMED | the source says it |
| WRONG | the source says something else |
| STALE | it used to be true, but the source has changed |
| UNSUPPORTED | no file says it (it was inferred, or written from memory) |
| MISLEADING | true as far as it goes, but incomplete or overstated enough to mislead |
| UNCHECKABLE | the repository cannot answer it (see below) |

## What the repository cannot answer

The repository cannot tell you the layout or pinned revision of a
consuming repository, GitHub-side
settings (branch protection, automatic deletion of merged branches),
GitHub's rendering beyond what `mdcore` encodes, what a harness does at
run time, and the output of any command nobody ran. Mark these as
unverified, or as read but not run. Don't upgrade a doc's claim about
them to a confirmed fact.

## Keeping the scope tight

Fix what the evidence shows and nothing more: no restyling and no
extra scope. Where the code determines behaviour but the doc may
describe the intended behaviour, state both and ask before overwriting
the doc. Code changes that the audit turns up are proposed, not made in
the same pass.

## See also

- `fact-hygiene`, `trim-docs`, `propose-issue`, `boyscouting`,
  `use-a-worktree`.
- Adapted from nixos-configs' `docs-audit-all` and `wiki-fact-check`
  skills, merged into one: this repository's docs are small enough for a
  single procedure, and its subagents only ever read.

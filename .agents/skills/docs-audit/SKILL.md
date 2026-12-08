---
name: docs-audit
description: Checks the claims in the README, AGENTS.md, skills and wiki against the code with read-only subagents, then verifies and applies the corrections.
when_to_use: Asked to audit, fact-check or verify the docs, a section of them, or find stale or wrong docs.
---

# Auditing the docs against the code

## Applies to

Asked to check that some or all of the docs say what the code does:
`README.md` (the checks table's hand cells, config keys, examples, design
notes), `AGENTS.md`, `.agents/skills/*/SKILL.md`, `.agents/rules/*.md`,
`wiki/**/*.md`, `.github/pull_request_template.md`, and the docstrings
those docs lean on. Not for:

| ask | what to do |
|---|---|
| a doc your own change made stale | fix it in that change (AGENTS.md, "A change that makes the README stale") |
| shorter or tighter prose | skill `trim-docs` |
| links, anchors, skill mentions, generated rows | `scripts/check` (mechanical only) |
| how a fact should be written so it doesn't rot | skill `fact-hygiene` |

## A clean lint is not accuracy

`scripts/check` passing means the links resolve, the anchors exist, the
skills named are real and the checks table matches the registry. It says
nothing about whether a hand-written cell describes what the check
enforces, whether a config key is still read, or whether a skill's
command still works. That is what this audit reads for (nixos-configs
§1: a checker that reports success has not been tested).

## Why the agents only read

Read-only agents cannot fight over a file, every correction passes
through one reader who checks it against the source, and a mistaken
finding costs a line of triage instead of a bad edit. Agents report
errors that are not there; a finding is a hypothesis until someone reads
the line it cites (nixos-configs §51).

## Steps

1. **Use a worktree** (skill `use-a-worktree`) and hold it still: commit
   or stash first, name the revision, and edit no doc while agents read.
2. **Collect leads.** Run `scripts/check` and keep any REVIEW lines.
   `git log --since=<date> --stat -- factcheck/` since the docs were last
   audited shows which checks changed under them. Leads only.
3. **Scope and partition.** List the docs and give each exactly one
   owner, aiming for two to three thousand words per agent (`wc -w`); an
   agent that reads more checks the prose instead of the code. The
   README is one owner's whole share. Give a wiki page and its
   `-for-agents` sibling to the same owner, and leave the generated
   regions out: they are checked by `generated`, not by reading.
4. **Start one agent per group**, in the background, read-only, with a
   capable model (a weak one confirms claims by reading other prose).
   Prompt template:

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
   > says) | one-sentence corrected wording; (3) what you could not read
   > or check, and why.

5. **Read the reports as data.** Verify yourself every finding that
   changes a rule, tells a reader to run something, is marked WRONG, or
   contradicts a skill. A finding without `path:line` evidence is a
   guess; drop it or check it.
6. **Route each confirmed finding to where its fix belongs.**
   - The doc under check is wrong: correct it.
   - The doc is right and a nearby docstring or comment disagrees: fix
     that at the source, in a file the audit already changes (skill
     `boyscouting`); otherwise propose it.
   - The code has a defect (a check that cannot fail, a default the
     README promises but the code doesn't apply): skill `propose-issue`.
     State the current behaviour in the doc, so the doc doesn't flip when
     the fix lands.
   - The repo cannot answer it: mark it unverified (skill
     `fact-hygiene`). Don't guess.
7. **Apply the corrections together**, each traceable to a source line.
   A hand cell of the README checks table is edited in place; a
   generated cell is fixed in the registry or not at all (`python3 -m
   factcheck fix-generated README.md`). A corrected wiki page gets its
   date bumped and its sibling followed (skill `wiki-sync`). Run
   `scripts/check`, commit with
   a `docs:` prefix, and land it with skill `ship` if asked to.
8. **Report** claims checked per agent, corrections made, issues
   proposed, what stays unverified, and the rung: sources read, commands
   run (AGENTS.md, "Say which rung you reached").

## Verdicts

| verdict | meaning |
|---|---|
| CONFIRMED | the source says it |
| WRONG | the source says otherwise |
| STALE | was true; the source changed |
| UNSUPPORTED | no file states it (an inference, or from memory) |
| MISLEADING | true as far as it goes, but incomplete or overstated enough to mislead |
| UNCHECKABLE | the repo cannot answer it (see below) |

## What the repo cannot answer

A consumer repo's layout or pinned revision, GitHub-side settings (branch
protection, auto-delete of merged branches), GitHub's renderer beyond
what `mdcore` encodes, what a harness does at runtime, and anything a
command prints that nobody ran. Mark these unverified or read-not-run.
Don't promote a doc's claim about them to a fact.

## Calibrate

Fix what the evidence shows and no more: no restyling, no scope growth.
Where the code is the authority for behaviour but the doc may state the
intent, state both and ask before overwriting. Code changes the audit
surfaces are proposed, not made in the same pass.

## See also

- `fact-hygiene`, `trim-docs`, `propose-issue`, `boyscouting`,
  `use-a-worktree`.
- Adapted from nixos-configs' `docs-audit-all` and `wiki-fact-check`
  skills, merged: this repo's docs are small enough for one procedure,
  and its agents always read only.

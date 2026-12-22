---
name: trim-docs
description: Tightens README, AGENTS.md and skill prose without breaking what the self-check pins or losing facts that matter.
when_to_use: Asked to tighten, trim or make more concise the README, AGENTS.md or a skill.
---

# Trimming docs for conciseness

## Applies to

You are asked to "tighten", "trim" or "make more concise" `README.md`,
`AGENTS.md` or a `.agents/skills/*/SKILL.md`. Use something else for:

| request | what to do |
|---|---|
| a claim that is wrong or out of date | fix it (skill `fact-hygiene`), or audit a set of docs (skill `docs-audit`) |
| a README that your own change made out of date | fix it in that change (AGENTS.md, "A change that makes the README or the book stale") |
| a module docstring or code comment | skill `explain-tricky-code` for a difficult one; otherwise leave it for the change that touches the code |
| a new skill | skill `new-skill` |
| mannered or unclear wording, when shorter text is not the goal | skill `plain-prose` |

## Record a baseline first

Run `scripts/check` before editing and keep its output. After editing,
it must still pass, with no REVIEW line that wasn't there before. That
script is what CI runs; its last step, `python3 -m factcheck check`, is
the self-check over this repository's own docs.

## What the self-check depends on

`python3 -m factcheck checks` lists every check, and `.agents/factcheck`
says which ones run here and over which files (`contents`, `dates` and
`siblings` are turned off for the README, AGENTS.md and skills). These
are the ones a trim can break:

- **`generated` checks the book's checks tables**, in
  `book/src/checks.md` and `book/src/bundled-plugins.md`. The rows between
  `<!-- generated:... -->` and `<!-- /generated -->` are
  produced from the registry. Never trim a generated cell. The two
  hand-written columns can be tightened; write a literal `|` in them as
  `\|`, and run `python3 -m factcheck fix-generated <page>` after any
  edit inside the region.
- **`anchors` treats headings as link targets.** A link's `#fragment`
  resolves to a heading, using GitHub's slug rules, so renaming a
  heading breaks every link to it. Before renaming one, search the
  repository for `#<slug>`, or don't rename it.
- **Prose quotes section names.** Skills refer to AGENTS.md sections
  by their heading or bold opening words ("AGENTS.md, "Public text"").
  `docrefs` checks such a quote only when the word "section" or
  "heading" is next to it and the sentence names exactly one `.md` page,
  in backticks or as a link. A plain AGENTS.md without backticks doesn't
  count, so in practice these references are not checked. Search for the
  old wording before changing a bold opening or a heading.
- **`skills` and `skill-files` check skill names and files.** A backticked name next to the word
  "skill" must name a real directory under `.agents/skills/`, and a
  skill's frontmatter must keep the shape described in skill
  `new-skill`.
- **`links` and `paths` check file references.** Relative links must resolve, and a
  backticked filename that names no tracked file produces a REVIEW
  finding.
- **`docrefs` reports bare counts.** A number of three or more directly before
  "files", "modules", "subdirectories", "hosts", "recipes" or "skills"
  (as in "five skills") is a finding. Numbers before other nouns are not
  checked but go out of date just the same. Don't add one while
  rewording; name the items or point at the command that counts them
  (skill `fact-hygiene`, kind 4).
- **Leave § numbers unchanged.** A "§N" here refers to nixos-configs' lessons index (see
  the top of AGENTS.md). Never change a number while trimming the
  sentence around it.

## What to cut

- A point made in several places: keep the fullest version in one place
  (usually AGENTS.md or the skill responsible for the task) and point to
  it from the others.
- The story of how something came about: replace it with one dated
  line.
- Commentary about the document itself, and repetition of a rule that
  the linked file already states.
- Piles of cross-references: one pointer per fact, not three.

## Rewriting for a plain tone

In the passages you edit, apply the reader test from AGENTS.md, "Write
plainly": a contributor who has not seen the history and arrives at a
sentence from a search or a link must be able to understand it and act
on it. The same section lists the usual ways a sentence fails that test,
such as a point buried after the story, an undefined term, a fragment
that relies on its heading, or filler words in place of a reason. A
trim that removes words but leaves the reader guessing has made the
text worse.

Fix only passages you are already editing for the trim. A repo-wide
change of tone in the same diff hides the real change.

## What to keep

Keep mechanisms, exact names of checks, config keys, flags and
functions, commands, dates, verification methods and what was verified,
and everything the self-check depends on (listed above). When unsure
whether a sentence matters, assume it does. Each item in the "Design
notes worth keeping" section of `wiki/internals/design-notes.md` records a decision made
after a bug; tighten the wording, but keep every note.

## How much to cut

Measure facts per sentence, not word count. The hard rules in AGENTS.md,
and a skill built from real incidents, keep their content; trim their
narration and introductions.

## Method

1. Run `wc -w README.md AGENTS.md .agents/skills/*/SKILL.md` and work
   from the largest file down: rewrite the worst ones fully, and make
   targeted edits where the text is already tight.
2. Read the whole file before editing it; much of the prose is needed
   for the reasons listed above.
3. A factual error you notice along the way gets fixed in the same
   change and mentioned in the commit body.
4. Run `scripts/check` and compare with the baseline. A clean run shows
   that the checked parts held, not that the meaning did, so reread the
   diff for any sentence whose claim changed.
5. After a large trim, run `python3 -m factcheck restatement`. It lists
   prose and fenced code that now appear in two files, and sections that
   retell each other in other words, which is where a later session is
   most likely to fix one copy and miss the other. It reports REVIEW
   findings only. It is opt-in in a repository's config; this
   repository turns it on, paraphrase included, in `.agents/factcheck`,
   so `scripts/check` prints its findings too.

Name the rung you reached: *self-check passes*, with nothing run on a
consuming repository.

## If something fails

- A hard finding names an anchor or a link: a heading was renamed. Put
  the heading back, or fix every link found by searching for `#<slug>`.
- A hard finding names a generated region: a cell inside it was trimmed.
  Run `python3 -m factcheck fix-generated <page>` and trim the source
  instead.
- A REVIEW count grew compared with the baseline: find the file that
  gained it and undo that cut.

## See also

- `fact-hygiene`, `docs-audit`, `new-skill`.
- Adapted from nixos-configs' `trim-docs` skill. That repository's
  wiki-only checks (date lines, page pairs, Contents blocks, concept
  entries) are left out here, because this repository's config turns
  them off for these files.

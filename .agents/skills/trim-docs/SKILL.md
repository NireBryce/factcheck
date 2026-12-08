---
name: trim-docs
description: Tightens README, AGENTS.md and skill prose without breaking what the self-check pins or losing facts that matter.
when_to_use: Asked to tighten, trim or make more concise the README, AGENTS.md or a skill.
---

# Trimming docs for conciseness

## Applies to

Asked to "tighten", "trim" or "make more concise" `README.md`,
`AGENTS.md` or a `.agents/skills/*/SKILL.md`. Not for:

| ask | what to do |
|---|---|
| a claim that is wrong or stale | fix it (skill `fact-hygiene`), or audit a set of docs (skill `docs-audit`) |
| a README made stale by your own change | fix it in that change (AGENTS.md, "A change that makes the README stale") |
| a module docstring or code comment | skill `explain-tricky-code` for a hard one; otherwise leave it to the change that touches the code |
| a new skill | skill `new-skill` |

## Baseline first

Run `scripts/check` before editing and keep its output. After editing it
must still pass, with no REVIEW line that wasn't there before. That
script is what CI runs; its last step, `python3 -m factcheck check`, is
the self-check over this repo's own docs.

## What the self-check pins in place

`python3 -m factcheck checks` lists every check; `.agents/factcheck`
says which ones run here and over which files (`contents`, `dates` and
`siblings` are disabled). The ones a trim can break:

- **`generated`: the README checks table.** The rows between
  `<!-- generated:checks-table ... -->` and `<!-- /generated -->` come
  from the registry. Never trim a generated cell. The two hand-written
  columns are yours to tighten; write a literal `|` there as `\|`, and
  run `python3 -m factcheck fix-generated README.md` after any edit
  inside the region.
- **`anchors`: headings are link targets.** A `#fragment` resolves to a
  heading slugged GitHub's way, so renaming a heading breaks every link
  to it. Grep `#<slug>` across the repo before renaming, or don't rename.
- **Section names quoted in prose.** Skills cite AGENTS.md sections by
  their bold lead or heading text ("AGENTS.md, "Public text""). `docrefs`
  checks such a quote only when the word "section" or "heading" sits next
  to it and the sentence names exactly one `.md` page in backticks or as
  a link. A bare AGENTS.md doesn't count, so these citations are
  effectively unchecked. Grep the old words
  before rewording a bold lead or a heading.
- **`skills` and `skill-files`.** A backticked name next to the word
  "skill" must name a real directory under `.agents/skills/`; a skill's
  frontmatter must keep the shape skill `new-skill` describes.
- **`links` and `paths`.** Relative links must resolve; a backticked
  filename that names no tracked file is a REVIEW.
- **`docrefs` bare counts.** A number from three up before "files",
  "modules", "subdirectories", "hosts", "recipes" or "skills" ("five
  skills") is a finding; other nouns go unchecked but rot the same way. Don't add one while
  rewording; name the items or point at the command that counts them
  (skill `fact-hygiene`, rule 4).
- **§ numbers.** A "§N" here points at nixos-configs' lessons index
  (AGENTS.md, header). Never change a number while trimming the sentence
  around it.

## Cut

- A point made in several places: keep the fullest statement in one
  place (usually AGENTS.md or the skill that owns the task) and point at
  it from the rest.
- How something came to be, told as a story: replace it with one dated
  line.
- Meta-commentary, and restating a rule the linked file already states.
- Bulk cross-references: one pointer per fact, not three.

## Rewrite for a plain tone

The readers are agents and contributors who have not seen the history
and need to act on the text. In the passages you touch:

- Lead with the instruction or fact, then give the reason in one
  sentence. Imperatives for instructions, declaratives for facts.
- Replace emphasis and filler (*deliberately, critically, importantly,
  actually, simply*, "it's worth noting") with what breaks if the point
  is ignored, or delete it.
- Say literally what you mean: no metaphors, rhetorical questions, or
  "not X, but Y" framing where a direct statement works.
- Define a term at first use and use one name per thing.
- Drop narration of the author's process ("I found"). State the result.
- Show a command with its expected output instead of describing it.

Fix only passages you are already editing. A repo-wide tone sweep buries
the real change in the diff.

## Keep

Mechanisms, exact check, config-key, flag and function names, commands,
dates, verification methods and what was verified, and every pinned
shape above. When unsure whether a sentence is load-bearing, treat it as
load-bearing. The "Design notes worth keeping" section of `README.md`
is there because each note cost a bug; trim its wording, not its notes.

## Calibrate

The metric is facts per sentence, not word count. AGENTS.md's hard rules
and a skill made of real incidents keep their content; trim their
narration and intros.

## Method

1. `wc -w README.md AGENTS.md .agents/skills/*/SKILL.md`, then work
   biggest-first: a full rewrite for the worst, targeted edits where the
   text is already tight.
2. Read the whole file before editing; much prose is load-bearing as
   listed above.
3. A factual error you notice in passing gets fixed in the same change
   and called out in the commit body.
4. Run `scripts/check` and compare against the baseline. A clean run
   says the pins held, not that the meaning did; reread the diff for a
   sentence whose claim shifted.

## See also

- `fact-hygiene`, `docs-audit`, `new-skill`.
- Adapted from nixos-configs' `trim-docs` skill. That repo's wiki-only
  pins (date lines, sibling pages, Contents blocks, concept entries) are
  dropped because this repo's config disables or lacks them.

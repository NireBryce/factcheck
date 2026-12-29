---
name: plain-prose
description: Rewrites mannered or indirect sentences in docs, skills and comments so a reader gets the point on first read, without changing what they say.
when_to_use: Asked to lint prose for mannered, Claude-sounding, indirect or unclear wording, or to make the README, book, wiki or comments plainer.
---

# Rewriting mannered prose

## Applies to

Use this skill when asked to lint `README.md`, `book/src/`, `wiki/`,
`AGENTS.md`, `.agents/skills/*/SKILL.md` or code comments for mannered
or indirect wording, as a task of its own. The rules it applies are in
AGENTS.md, "Write plainly"; this skill is the procedure for applying
them to text that already exists.

Use something else for these:

| request | what to do |
|---|---|
| shorter text | skill `trim-docs` |
| a claim that is wrong or out of date | skill `fact-hygiene`, or skill `docs-audit` for a set of docs |
| a passage you are already editing for another reason | fix its wording in that change (skill `boyscouting`) |
| a hard mechanism that needs a longer comment | skill `explain-tricky-code` |

## Why this exists

An LLM writes sentences that sound finished but make the reader decode
them: a rule told as an aphorism, a file that "knows" something, a
sentence with no subject that leans on its heading. Each one costs every
later reader a second read, and a reader who decodes it wrongly acts on
the wrong rule. A rewrite can also change what the sentence says, which
is worse than leaving it, so the procedure ends with a meaning check.

## What to rewrite

Each kind below has a before and after from a real rewrite, in this
repository or in the repositories its skills were adapted from. More
pairs are on `wiki/meta/claude-language-examples.md`.

| Kind | Before | After |
|---|---|---|
| Oblique: the reader decodes the rule | Assuming *no* is the mistake this flow exists to prevent | If unsure whether an ask means `main`, ask; don't assume it doesn't. |
| Aphorism | the vaguer true statement outlives the sharper false one | Don't state more precisely than you checked |
| No subject or verb | Not `gh pr merge --delete-branch`: it removes only the remote branch. | Do not use `gh pr merge --delete-branch`: it removes only the remote branch. |
| Personification | A later rename can't know the sentence exists. | A later rename doesn't update the sentence. |
| Referent far back | must not pass too few arguments: the second is an error | a missing argument is an error |
| Actor hidden | Checked lazily, when something reads `flake.modules` | The check is lazy and runs when something reads `flake.modules` |
| Heading as half the sentence | under "Before you start": a worktree | Do all work in a worktree. |

The kinds AGENTS.md "Write plainly" lists apply too: signal words such
as *simply* and *notably*, metaphors, rhetorical questions, "not X, but
Y" where a direct statement works, triplets chosen for rhythm, and the
writer's own story ("I found").

## What to leave

- Facts, exact names, commands, finding tags, error message text, dates,
  version numbers, and every qualifier about confidence (skill
  `fact-hygiene`).
- Headings, because other pages link to them as anchors. If a heading
  must change, grep for `<file>#` and fix the links in the same change.
- Code, strings and messages. In a code file, edit comments only. A
  finding message or CLI output that a test, the book or the README
  quotes changes only together with those quotes.
- Anything a check pins: generated table cells, text portals and mirror
  targets (edit the source and run the fixer instead), and lines a pin's
  `contains` names. Skill `trim-docs`, "What the self-check depends on",
  lists them.
- Table cells that are short noun phrases.
- Text that is terse but plain. If unsure whether a phrase is mannered,
  leave it. Make the smallest edit that makes the sentence plain; don't
  add content or restructure a section.

## Steps

1. Do the work in a worktree (skill `use-a-worktree`), and record the
   self-check baseline: run `scripts/check` and keep its REVIEW lines.
2. Read each file in full. For each sentence, ask whether a contributor
   who arrived at it from a search could act on it after one read. If
   not, find its kind in the table above and rewrite it. For code,
   `scripts/comments.py [PATH ...]` prints every comment and docstring
   line as `path:line: text`, without the code around it. Its `--grep`
   finds candidates by marker word, such as
   `--grep '\b(knows?|wants?|deliberately|actually|silently)\b'`, but
   habits with no marker word, such as an aphorism, show up only in a
   full read.
3. Do the read-through AGENTS.md "Write plainly" describes, on each
   file you changed, and cut the sentences it lists.
4. Check that each edit kept its meaning (next section). Read the whole
   diff with `git diff -U1` and compare every changed line with the one
   it replaced.
5. Rewrap any line the edit pushed past its neighbours (about 72-75
   columns).
6. Run `scripts/check`. It must pass, and the REVIEW lines must match
   the baseline apart from line numbers. A book chapter whose text you
   changed is re-run by `tests/test_book_walkthrough.py`, part of the
   same command.
7. Add any rewrite that shows a kind the examples page lacks to
   `wiki/meta/claude-language-examples.md`, with both versions as they
   were.
8. Report the rung reached: normally *self-check passes*.

## Check each edit kept its meaning

A plainer sentence that says something else is worse than the original.
These meaning changes were found while reviewing a rewrite pass in
another repository on 2026-10-23:

- **A guessed referent.** "A file may be called only with `lib` and
  `inputs`" became "`scan.nix` takes only ...", but the file meant was <!-- path-ok: a file of the repository where this rewrite happened -->
  a user's module file. Before resolving "it", "a file" or "this", find
  what it refers to in the code or the surrounding text.
- **A swapped verb.** "see each other's checkouts" became "change each
  other's checkouts".
- **A softened or hardened claim.** "puts you back" became "can put you
  back"; "however small" became "however small the cause".
- **A lost implication.** "an infinite recursion waiting for the right
  tree" became "causes infinite recursion on the right tree", which drops
  the fact that no current tree triggers it.
- **A rewrite no plainer than before.** "This is the opposite trade"
  became "This style trades the other way".

## If something fails

- `scripts/check` reports `GEN ERROR`, `PORTAL DRIFT` or `MIRROR DRIFT`:
  an edit landed inside a generated region, text portal or mirror target.
  Undo it there and make it in the source (step 2).
- A book walk-through test fails: an edit changed a command or the
  output a chapter quotes. Restore the quoted text (step 2).
- A new REVIEW `RESTATEMENT` line: the rewrite now matches another doc's
  wording. Reword one of them, or keep the overlap if it is by design
  (step 3).

## See also

AGENTS.md, "Write plainly"; `wiki/meta/claude-language-examples.md`;
skills `trim-docs`, `fact-hygiene`, `boyscouting`.

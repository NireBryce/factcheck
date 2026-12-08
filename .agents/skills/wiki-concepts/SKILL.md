---
name: wiki-concepts
description: Records new concepts on the wiki's recent-concepts page, rotates old ones into the glossary, and runs Haiku passes that check entries and list missing ones.
when_to_use: A change introduces a new term, convention or mechanism, the self-check reports a CONCEPTS finding, or asked whether the concepts pages are still relevant or complete.
---

# Keeping the wiki's concept pages current

## Applies to

- A change introduces a term, convention or mechanism that a reader will
  meet without a definition: a new kind of line in a page, a new check
  name, a new report section, a new hook. Add an entry in the same change.
- `scripts/check` prints a `CONCEPTS` finding: a hard one (over the cap,
  a broken entry, an anchor gone) fails the run; a `REVIEW` one says
  entries are due for the relevance pass or the new-concepts sweep is due.
- Asked whether the concept pages or glossary are still accurate.

Not for: a new wiki page (skill `new-wiki-page`), facts a change made stale
elsewhere in the wiki (skill `wiki-sync`), or a one-off name used in one
file. If the term only matters inside one module, its comment is the
definition.

## The pages

- `wiki/concepts/recent.md`: newest first, capped at the wiki's long-page
  word count (`.agents/factcheck` `[siblings] required-words`, default
  1,000, counted like `wc -w`, whole file).
- `wiki/concepts/glossary.md`: what aged off `recent.md`, alphabetical, no
  cap.

Entry shape and every rule: the docstring of
`wiki/meta/scripts/concepts.py`. In short:

```md
### Term
_Introduced: YYYY-MM-DD · Checked: YYYY-MM-DD_

One short paragraph: what it is and why it exists.

Where: `path/that/carries/it`, `another/file`
Anchor: `literal text found in one Where file`
```

`Introduced` is when the repo gained the concept: take it from git
(`git log -S'<anchor>' --reverse --format='%ad %h' --date=short`), not
from today. Choose an `Anchor` that names the concept itself, so a rename
or removal makes it disappear. Follow skill `fact-hygiene`: no counts or
values copied from the `Where` files.

## Adding a concept

1. Write the entry at the top of `## Entries` in `recent.md`. Set
   `Checked` to today.
2. Run `wiki/meta/scripts/concepts.py rotate`. If the page is over the cap it moves
   the oldest entries into the glossary in alphabetical order and bumps
   both pages' dates. It prints what moved.
3. Run `scripts/check`.

## How the Haiku passes run

`wiki/meta/scripts/concepts.py review` and `wiki/meta/scripts/concepts.py suggest` call `claude
-p` on Haiku themselves: no tools, no settings files, no MCP servers, a
short system prompt, an empty working directory. Measured 2026-12-05 on
the same input: about 3.5k input tokens per call, against about 45k for a
Haiku subagent, most of it the subagent's starting context.

They run only on a subscription login. Each first drops the environment
variables that switch to API-key or cloud-provider billing, then asks
`claude auth status --json` and refuses unless it reports a claude.ai
login on the first-party API (the script's docstring has the detail). On a
refusal (exit 2, a `not a subscription login` message), **stop and tell
the user**. Don't fall back to a subagent: under API-key billing that
costs money too. If `claude` is missing (another harness), do the same
reading yourself from `wiki/meta/scripts/concepts.py brief` output, a few lines per
entry.

Check every flag against the source before editing. Haiku sees a few
lines per file and misses some wording drift, so `review` asks it
`REVIEW_RUNS` times and reports any entry one run flagged.

## Relevance pass (when `scripts/check` reports entries due)

`scripts/check` checks, without a model, that every `Where` path exists and the
anchor is still in one of them. This pass checks meaning: whether the
definition still matches what the anchor's surroundings say. It covers
only entries whose `Checked` date is at least `REVIEW_DAYS` old (set in
the script), so a pass reads only the due entries.

1. Run `wiki/meta/scripts/concepts.py review` (`--all` for every entry). It prints
   `FLAGGED <term> (k/n runs)` with each run's `REWORD` or `STALE`
   reason, `UNANSWERED <term>` for an entry some run skipped, and the
   entries every run kept.
2. Check every `FLAGGED` and `UNANSWERED` entry against the source: read
   the `Where` file around the anchor yourself.
   - Nothing wrong: no edit.
   - Wording drifted: fix the definition, `Where` or `Anchor`.
   - Concept gone, confirmed: delete the entry (git history keeps it). If
     it moved, update the entry instead.
3. Run `wiki/meta/scripts/concepts.py checked "<Term>" "<Term>" ...` for every entry
   the pass covered, edited or not.
4. Run `scripts/check`.

## New-concepts sweep (when `scripts/check` reports the sweep date old)

`recent.md` carries `_Last swept for new concepts: YYYY-MM-DD_`. The sweep
finds concepts added without an entry, which the `wiki-sync` trigger
should have caught.

1. Run `wiki/meta/scripts/concepts.py suggest`. It collects the lines added since the
   sweep date to README.md, AGENTS.md, rules, skills and the wiki (not
   the concept pages), and prints up to 8
   `CANDIDATE <term>: <file> -- <meaning>` lines that no entry covers. If
   it says the input was capped, rerun with a later `--since` for the rest.
2. For each candidate, open the file and decide. Add an entry ("Adding a
   concept" above) only for a term a reader meets across pages without a
   definition. Skip one-page vocabulary and anything the file defines
   where the reader meets it.
3. Run `wiki/meta/scripts/concepts.py swept`, then `scripts/check`.

## Hard findings

| Finding | Fix |
|---|---|
| over the cap | `wiki/meta/scripts/concepts.py rotate` |
| anchor in none of its Where files | find where the concept went (skill `git-archaeology`); update `Where`/`Anchor`, or delete the entry if it's gone |
| Where path does not exist | the file moved or was deleted; same as above |
| not newest first / not alphabetical | reorder; `rotate` writes the glossary in order |
| also an entry on the other page | keep one |
| missing date line, definition, Where or Anchor | complete the entry |
| no sweep line, or a future sweep date | restore `_Last swept for new concepts: YYYY-MM-DD_` above `## Entries` with a real date |

## See also

`wiki/meta/scripts/concepts.py` (format, rotation, the Haiku calls and
their billing guard),
`plugins/wiki_concepts.py` (what `scripts/check` checks), skill `wiki-sync`
(its new-concept step points here). Adapted from nixos-configs' `wiki-concepts`
skill.

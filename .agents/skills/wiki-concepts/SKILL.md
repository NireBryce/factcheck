---
name: wiki-concepts
description: Records new concepts on the wiki's recent-concepts page, rotates old ones into the glossary, and runs Haiku passes that check entries and list missing ones.
when_to_use: A change introduces a new term, convention or mechanism, the self-check reports a CONCEPTS finding, or asked whether the concepts pages are still relevant or complete.
---

# Keeping the wiki's concept pages current

## Applies to

- A change introduces a term, convention or mechanism that readers will
  meet without a definition, for example a new kind of line on a page, a
  new check name, a new report section, or a new hook. Add an entry in
  the same change.
- `scripts/check` prints a `CONCEPTS` finding. A hard one (the page is
  over its length limit, an entry is malformed, or an anchor is gone)
  fails the run. A `REVIEW` one says that some entries are due for the
  relevance pass, or that the new-concepts sweep is due.
- You are asked whether the concept pages or the glossary are still
  accurate.

Use something else for a new wiki page (skill `new-wiki-page`), for
facts a change made out of date elsewhere in the wiki (skill
`wiki-sync`), or for a name used in only one file. If a term only
matters inside one module, the comment in that module is its
definition.

## The pages

- `wiki/concepts/recent.md` lists the newest entries first and is limited to the wiki's
  long-page word count (`.agents/factcheck` `[siblings] required-words`,
  1,000 by default, counted over the whole file the way `wc -w` counts).
- `wiki/concepts/glossary.md` holds entries that have moved off
  `recent.md`, in alphabetical order, with no length limit.

The docstring of `wiki/meta/scripts/concepts.py` gives the entry format
and every rule. In short:

```md
### Term
_Introduced: YYYY-MM-DD · Checked: YYYY-MM-DD_

One short paragraph: what it is and why it exists.

Where: `path/that/carries/it`, `another/file`
Anchor: `literal text found in one Where file`
```

`Introduced` is the date the repository gained the concept. Take it
from git (`git log -S'<anchor>' --reverse --format='%ad %h'
--date=short`), not from today's date. Choose an `Anchor` that names the
concept itself, so that renaming or removing the concept also removes
the anchor text. Follow skill `fact-hygiene`: don't copy counts or
values from the `Where` files into the entry.

## Adding a concept

1. Write the entry at the top of the `## Entries` section in
   `recent.md`, with `Checked` set to today.
2. Run `wiki/meta/scripts/concepts.py rotate`. If the page is over its
   length limit, this moves the oldest entries into the glossary in
   alphabetical order, updates the dates on both pages, and prints what
   it moved.
3. Run `scripts/check`.

## How the Haiku passes run

`wiki/meta/scripts/concepts.py review` and
`wiki/meta/scripts/concepts.py suggest` call `claude -p` with the Haiku
model directly. They run it with no tools, no settings files, no MCP
servers, a short system prompt, and an empty working directory. In a
measurement on 2026-12-05 with the same input, this used about 3.5k
input tokens per call, compared with about 45k for a Haiku subagent,
most of which was the subagent's starting context.

They run only with a subscription login. Each command first removes the
environment variables that would switch billing to an API key or a
cloud provider, then runs `claude auth status --json`, and refuses to
continue unless it reports a claude.ai login on the first-party API (the
script's docstring has the details). If it refuses (exit status 2 and a
`not a subscription login` message), **stop and tell the user**. Don't
use a subagent instead: under API-key billing that also costs money. If
the `claude` command is not available (for example in another harness),
do the same reading yourself from the output of
`wiki/meta/scripts/concepts.py brief`, which gives a few lines per entry.

Check each thing Haiku flags against the source before editing. Haiku
sees only a few lines per file and misses some changes in wording, so
`review` asks it `REVIEW_RUNS` times and reports any entry that at least
one run flagged.

## Relevance pass (when `scripts/check` reports entries are due)

`scripts/check` verifies, without using a model, that every `Where` path
exists and that the anchor text is still in one of those files. This
pass checks meaning: whether the definition still matches what the code
around the anchor says. It covers only entries whose `Checked` date is
at least `REVIEW_DAYS` old (a value set in the script), so each pass
reads only the entries that are due.

1. Run `wiki/meta/scripts/concepts.py review` (add `--all` to cover
   every entry). It prints `FLAGGED <term> (k/n runs)` with each run's
   `REWORD` or `STALE` reason, `UNANSWERED <term>` for an entry that
   some run skipped, and the entries that every run kept.
2. Check each `FLAGGED` and `UNANSWERED` entry against the source by
   reading the `Where` file around the anchor yourself.
   - If nothing is wrong, don't edit it.
   - If the wording has drifted, fix the definition, `Where` or
     `Anchor`.
   - If you have confirmed the concept is gone, delete the entry (git
     history keeps it). If it moved, update the entry instead.
3. Run `wiki/meta/scripts/concepts.py checked "<Term>" "<Term>" ...`
   for every entry the pass covered, whether you edited it or not.
4. Run `scripts/check`.

## New-concepts sweep (when `scripts/check` reports the sweep date is old)

`recent.md` contains a line `_Last swept for new concepts: YYYY-MM-DD_`.
The sweep looks for concepts that were added without an entry, which
the `wiki-sync` step should have caught.

1. Run `wiki/meta/scripts/concepts.py suggest`. It collects the lines
   added since the sweep date to README.md, the book, AGENTS.md, the
   rules, the skills and the wiki (excluding the concept pages), and prints up to
   eight `CANDIDATE <term>: <file> -- <meaning>` lines for terms that no
   entry covers. If it says the input was truncated, run it again with a
   later `--since` date to see the rest.
2. For each candidate, open the file and decide. Add an entry (see
   "Adding a concept" above) only for a term that readers meet on
   several pages without a definition. Skip vocabulary used on only one
   page, and anything the file defines where the reader first meets it.
3. Run `wiki/meta/scripts/concepts.py swept`, then `scripts/check`.

## Hard findings

| Finding | Fix |
|---|---|
| over the length limit | `wiki/meta/scripts/concepts.py rotate` |
| anchor in none of its Where files | find where the concept went (skill `git-archaeology`); update `Where`/`Anchor`, or delete the entry if the concept is gone |
| Where path does not exist | the file was moved or deleted; handle it as above |
| not newest first / not alphabetical | reorder the entries; `rotate` writes the glossary in order |
| also an entry on the other page | keep only one |
| missing date line, definition, Where or Anchor | complete the entry |
| no sweep line, or a sweep date in the future | restore `_Last swept for new concepts: YYYY-MM-DD_` above `## Entries` with a real date |

## See also

`wiki/meta/scripts/concepts.py` (entry format, rotation, the Haiku calls
and their billing guard), `plugins/wiki_concepts.py` (what
`scripts/check` checks), and skill `wiki-sync` (whose new-concept step
points here). Adapted from nixos-configs' `wiki-concepts` skill.

# Finding retold passages

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page explains the paraphrase comparison of the `restatement` check,
which reports two sections that explain the same thing in different
sentences. When a fact is written in two places, a later change can update
one and miss the other. The book's
[`restatement`](../../book/src/checks.md#restatement) section lists every setting of
the check.

## Quick facts

- Set `enable = true` and `paraphrase = true` under `[restatement]` to turn
  the comparison on. Its findings are REVIEW findings, which do not fail a
  run by themselves.
- It scores two sections in different files from 0 to 1 by the words they
  share, in any order, and reports a pair at `paraphrase-min` (0.45) or
  above.
- For a pair that overlaps on purpose, add the two files to `exempt-pairs`.
- It misses a short summary of a long section, the same facts in different
  words, and sections with fewer than 15 distinct words.

## Contents

- [Quick facts](#quick-facts)
- [Turn it on](#turn-it-on)
- [An example](#an-example)
- [How the score is computed](#how-the-score-is-computed)
- [Act on a finding](#act-on-a-finding)
- [Choose a threshold](#choose-a-threshold)
- [What it misses](#what-it-misses)
## Turn it on

The comparison is off by default. Set both keys in `.agents/factcheck`:

```toml
[restatement]
enable = true
paraphrase = true
```

`factcheck restatement` runs the check alone, and `factcheck check` runs
it with the others. Every paraphrase finding is a REVIEW finding, so by
itself it does not fail a run.

## An example

A README has this section:

```md
## Releasing

Tag the release commit and push the tag. The release workflow builds the
archive, signs it with the project key and uploads it to the download
server. If the key cannot sign, the workflow stops and users see no new
release.
```

A second page, `docs/deploy.md`, retells it: <!-- path-ok: a file of the example repository -->

```md
## How a release is published

Pushing a tag starts the workflow. It builds an archive, uploads the
signed archive to the server where users download it, and stops before
the upload when the project key cannot sign.
```

The two share no run of 8 words, so the check reports nothing while
`paraphrase` is off. With it on, in a repository that also has two
unrelated sections, the check reports the pair:

```text
$ factcheck restatement
REVIEW   README.md:3: paraphrase: section “Releasing” uses the same words as “How a release is published” at docs/deploy.md:3 (similarity 0.48)
  -> RESTATEMENT: see the same prose in two docs: keep the fact in one place and point to it from the other, unless the overlap is by design
```

The finding gives the heading and line of both sections, and their score.

## How the score is computed

1. The check splits each file of the `docs` scope (every markdown file,
   unless the `[scopes]` table in the config says otherwise) into sections.
   A section is the text under one `##` to `######` heading, up to the next
   heading of any level, so a subsection is compared on its own. Fenced
   code, the Contents list, text portals and generated regions are left
   out.
2. It reduces each section to a list of words. It lowercases them, drops
   backticked text and common words such as "the", and trims the endings
   `-ing`, `-es`, `-ed` and `-s` where at least four letters remain, so
   "loads" matches "loaded". The
   heading's own words are not counted. Link addresses and HTML comments
   are counted. A section with fewer than 15 distinct words left is not
   compared.
3. It weights each word. A word counts for more when the section repeats
   it and when few other sections use it. A word that every section uses
   counts for nothing.
4. It compares every pair of sections that are in different files. The
   score is 0 when they share no weighted word and 1 when they use the
   same words in the same proportions. Word order does not matter. This
   measure is called tf-idf cosine similarity.

The code is `paraphrase_overlaps` and `sections_of` in
`factcheck/checks/restatement.py`.

## Act on a finding

Read both sections, then choose one of these:

- **They state the same facts.** Keep one, and replace the other with a
  link to it.
- **They overlap on purpose**, such as a tutorial and the reference it
  introduces. Add the pair of files to `exempt-pairs`, with a comment
  saying why. Each entry is two regular expressions over file paths, in
  either order:

  ```toml
  [restatement]
  exempt-pairs = [
    # The tutorial teaches what the README lists as reference.
    ["^README\\.md$", "^docs/tutorial/"],
  ]
  ```

  An exempt pair is left out of the prose and code comparisons too. There
  is no marker that exempts one section or one line.
- **They only share a topic.** Raise `paraphrase-min` if several findings
  are like this.

A `<page>.md` and its `<page>-for-agents.md` sibling are skipped unless
`siblings = true`.

## Choose a threshold

`paraphrase-min` is the lowest score reported, 0.45 by default. Start
there and read the findings from the top, because they are listed with the
highest score first. Then set `paraphrase-min` a little below the lowest
score of a pair that did retell the same facts. To look for retellings that
score under 0.45, lower the setting for one run. This repository uses 0.5;
`.agents/factcheck` says why beside the setting.

The paraphrase comparison reports at most `top` pairs (15 by default). Its
findings are the ones whose message starts with `paraphrase:`. If there are
exactly `top` of them, there may be more: raise `top` to see them. The
prose and code comparisons each have the same limit.

A score depends on every section in the `docs` scope, because the word
weights do. Adding or removing docs can move a pair across the threshold
without an edit to either section.

## What it misses

- **A short summary of a long section.** The long section has many words
  the summary lacks, so the score is low.
- **The same facts in different vocabulary.** Two sections match only on
  words they share. "Delete" does not match "remove". Some forms of one
  word do not match either, such as "release" and "releases".
- **Two sections in the same file.** Only sections in different files are
  compared.
- **Short sections, and text under a `#` heading or above the first
  heading.** None of these is compared.
- **A very small set of docs.** With only two sections long enough to
  compare, every word they share is in every section and counts for
  nothing, so the score is 0 even when they are identical.

The time the comparison takes grows with the square of the number of
sections. [Known limits](../internals/known-limits.md#restatement-paraphrase-compares-every-pair-of-sections)
has the measurements.

See also: [keeping copies in step](keeping-copies-in-step.md) ·
[guides index](00-INDEX.md)

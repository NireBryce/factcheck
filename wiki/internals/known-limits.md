# Known limits

_Last modified: 2026-12-22_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists limits in factcheck's checks that are known and
accepted for now, each with the fix that was considered, why it was
put off, and the condition for revisiting it. Read the entry for a
check before changing how it scales or what it matches, so that the
change starts from the measurements already taken. Add an entry when a
fix is weighed and put off.

## Contents

- [restatement: paraphrase compares every pair of sections](#restatement-paraphrase-compares-every-pair-of-sections)
## restatement: paraphrase compares every pair of sections

[Finding retold passages](../guides/finding-retold-passages.md) explains
the `restatement` check's paraphrase comparison. With `paraphrase = true`,
the check compares every section (the text under one H2 to H6 heading)
with every section of the other docs by tf-idf cosine similarity
(`paraphrase_overlaps` in `factcheck/checks/restatement.py`). The time
it takes grows with the square of the number of sections.

Measured on 2026-12-21 with factcheck at 127af67, calling the
comparison functions directly with `restatement` forced on:

| repository | docs | sections | pairs | paraphrase | prose | code |
|---|---|---|---|---|---|---|
| factcheck (`experimental` at 127af67) | 48 | 251 | 31k | 0.11 s | not timed | not timed |
| nixos-configs (`experimental` at 6dae3d4a) | 212 | 753 | 283k | 1.2 s | 0.27 s | 0.09 s |

At the same cost per pair, 1,000 sections would take about 2 s and
2,500 sections about 11 s. These two figures are extrapolated, not
measured.

**Fix considered: an inverted index.** Map each word to the sections
that use it, and compare only sections that share a word. Two versions
were measured on nixos-configs:

| version | pairs still compared |
|---|---|
| exact: skip only pairs that share no word, which score 0 | 90% |
| index only words used in at most 10% of sections | 59% |
| index only words used in at most 5% of sections | 32% |
| index only words used in at most 2% of sections | 11% |

**Why it was put off.** The exact version gives the same results but
skips only 10% of pairs, because common words such as "check" and
"file" link almost every pair of sections. The versions that skip more
are approximate: two sections that retell the same passage in
mid-frequency words, with no rare word in common, are never compared,
and that is the case the paraphrase comparison exists to find. A
cutoff set too high fails silently, by reporting fewer findings with
no error. At the measured sizes the whole comparison takes about a
second, and only in repositories that set `paraphrase = true`.

**Revisit when** a repository that turns paraphrase on has a few
thousand sections, or the comparison takes long enough to matter in a
pre-commit hook. An approximate version then needs a parity run on a
consumer that compares its findings with the exact version's, and a
test that the existing paraphrase fixtures in
`tests/test_restatement.py` are still reported.

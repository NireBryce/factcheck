# Wiki style guide, for agents

_Last modified: 2026-12-08_

Condensed from [styleguide.md](styleguide.md). Rules only. Prose style:
`AGENTS.md` "Write plainly".

## Where a page goes

| Place | Holds |
|---|---|
| `wiki/` root | `00-INDEX.md` + `README.md` symlink only |
| `wiki/meta/` | styleguide pair, skills index, recent-pages tables, `scripts/` |
| `wiki/concepts/` | `recent.md` (newest first, capped), `glossary.md` (alphabetical) |
| `wiki/<topic>/` | two or more pages sharing a reader; own `00-INDEX.md` + `README.md` symlink, linked from the root index |
| `<page>-for-agents.md` | condensed sibling of a long page |
| `<page>-history.md` | resolved incidents whose outcome matters; not the default; skill `wiki-history-sweep` |

History test: does understanding *current* behaviour need the paragraph? Yes: stays. Only how it came to be: moves, leaving a 1-2 sentence summary and a link.

## Every page

1. `# Title`
2. `_Last modified: YYYY-MM-DD_`: bump on a content change, not on a mechanical touch. `dates` checks shape and future dates only.
3. intro prose, then the condensed-version blockquote if it has a sibling
4. `## Contents` from `python3 -m factcheck fix-contents <page>`, only the page you changed. None on `<page>-for-agents.md` or concept pages; `<page>-history.md` keeps one.

- kebab-case; `00-INDEX.md` only for a directory index; never link to a `README.md` symlink.
- Dates absolute.
- Index over restatement: link to the file holding the fact. Exceptions: the styleguide, concept entries.
- See also: sideways to siblings, outward to the skill.

## Two audiences per page

Over **1,000 words**: a `<page>-for-agents.md` sibling (long narrative) **or** `## Quick facts` as the first section after Contents (compact or procedural). Fold a pair when the sibling is over ~45% of its source or the halves change together.

- **In**: paths, config keys, commands, check names, each trap as one line, tables.
- **Out**: history, what was tried, who confirmed it, reasoning, see-also sprawl.
- **Keep** qualifiers (`unverified`, `last checked <date>`): whether it was verified is part of the fact.
- Never needs one: `<page>-history.md`, the glossary.

`siblings` fails on: orphan sibling; long page with neither shape; **sibling `_Last modified:_` older than its source**; missing back-links. Over 50% of source words: REVIEW only.

No-op source edit: `_Sibling reviewed: YYYY-MM-DD -- <reason>_` on the sibling, reason mandatory, no future date. Never bump the sibling's date to clear a finding.

## Links

Relative paths, recomputed for depth; link both ways. `links`: missing file. `anchors`: missing heading. `paths`: backticked path naming no tracked file.

## Rotting

- The change that makes a page stale fixes it (skill `wiki-sync`).
- Generated regions: `<!-- generated:<name> ... -->` to `<!-- /generated -->`. Change the source, run `python3 -m factcheck fix-generated <page>`. Never edit inside. No date bump. `generated` fails while stale.
- Region plugins: `plugins/wiki_skills_index.py`, `plugins/wiki_recent_regions.py`. `.githooks/pre-commit` regenerates the recent-pages tables when a wiki page is staged.
- New term or mechanism: entry on `wiki/concepts/recent.md`; the `concepts` check fails when its anchor leaves every `Where` file. Skill `wiki-concepts`.

See also: [styleguide.md](styleguide.md) · [../00-INDEX.md](../00-INDEX.md)

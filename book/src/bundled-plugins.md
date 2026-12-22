# Bundled plugins

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

A bundled plugin is a check that ships with factcheck but runs only in a
repository whose config turns it on by name:

```toml
[plugins]
bundled = ["contents", "dates", "siblings"]
```

Each one enforces a particular way of keeping docs rather than a fact
every repository shares, such as a `## Contents` block on every page or
a `_Last modified:` line under every title. Without a config they would
report dozens of findings on a repository that keeps its docs another
way. A bundled check that is off is still listed by `factcheck checks`
(as `bundled, off`), has `--help`, and is a valid `--skip` or
`[checks] disabled` name. Running it by name while it is off exits
with status 2 and prints the `[plugins] bundled` line that turns it on,
so an off check never reports a pass.

Two config mistakes also stop the run with exit status 2:

- a name in `[plugins] bundled` that is not a bundled check (the message
  lists the bundled checks);
- a setting that only an off bundled plugin reads, such as
  `[contents] exempt` while `contents` is not in `[plugins] bundled`
  (the message names the `bundled` line to add). Without this error,
  deleting the `bundled` line would turn the plugin off while its
  settings stayed in the config, and the run would still pass.

A setting another check also reads is accepted while that check is on:
`[dates] line` while `contents` or `siblings` is on, `drift` is enabled
or `[skill-files] last-modified` is set; `[siblings] suffix` while
`restatement` is enabled; `[lessons] page` while `history` is on. These
lists are kept in `factcheck/bundled/__init__.py` (`OWN_KEYS`,
`ALSO_READ_BY`), and a test fails when a check reads a bundled plugin's
section without being listed.

To keep a bundled plugin off and keep its settings, list it in
`[checks] disabled`.
`fix-contents` stays available either way, because a fixer only rewrites
the files it is given.

`factcheck fix-generated book/src/bundled-plugins.md` regenerates this
table, and each name links to the plugin's section after it.

<!-- generated:bundled-table -- from the check registry, by factcheck; change the source, not this table. Hand-written, kept per row: what it checks, settings it reads -->

| check | what it checks | settings it reads |
|---|---|---|
| [`contents`](#contents) | Checks that a page's `## Contents` list matches its headings. | scope `pages`, `[contents] exempt, min-headings` |
| [`dates`](#dates) | Checks the `_Last modified:` line on each page. | scope `pages` and any listed in `[dates.scopes]`, `[dates] line, exempt, scopes` |
| [`siblings`](#siblings) | Checks `<page>-for-agents.md` pairs. | scope `pages`, `[dates] line`, `[siblings] suffix, required-words, budget, fold-heading, exempt` |
| [`lessons-index`](#lessons-index) | Checks that a numbered lessons index is complete. | `[lessons] page` (required, no default), `dir` (default: `page` without `.md`), `exempt, fields, marker`; table shape: `shape, columns, rule-column, home-column, min-overlap`, `[skills] dirs` |
| [`history`](#history) | Reports lesson numbers that left the lessons index but are still cited. | `[history] enable`, `[lessons] page`, scope `docs` |
| [`no-faces`](#no-faces) | Reports kaomoji and text faces in git-tracked files. | `[no-faces] exempt, glyphs, ascii-faces, allow-marker` |

<!-- /generated -->

## `contents`

Checks that a page's `## Contents` list matches the page's own headings,
and that every page that should have one has one: a page with at least
`min-headings` `##` headings (default 1) that is not exempt.

## `dates`

Checks that the `_Last modified: YYYY-MM-DD_` line exists right after
the title, in exactly the configured shape, and names a real date that
is not in the future. `[dates.scopes]` maps more scopes to a position:
`top` (after the title, the default for `pages`) or `bottom` (the last
non-blank line, for files such as skills). A scope that `[dates.scopes]`
doesn't list, other than `pages`, is not checked.

## `siblings`

Checks `<page>-for-agents.md` pairs. It reports:

- a sibling with no source page;
- a long source with no sibling, unless its first section is
  `## Quick facts`;
- a sibling older than its source, unless a dated reviewed-line says
  why;
- a sibling over its word budget (REVIEW only);
- a page of a pair that does not name the other's filename.

## `lessons-index`

Checks that a numbered lessons index is complete:

- one `- **§N**` entry per lesson, each linking its own `N-slug.md` <!-- path-ok: example names -->
  article, stating the rule and carrying the required fields (default
  `Home:` and `Enforced:`);
- an article for every number;
- no gaps from 1 to the highest number.

The check is off until `page` is set.
With `shape = "table"`, the page is instead one table (default header
Lesson, Rule, Home): every row has a Home, and every skill and path the
Home names resolves (a hard finding). A Home whose files share none of
the rule's distinctive terms is a REVIEW.

## `history`

Reports lesson numbers that left the lessons index but are still cited
elsewhere: git history shows the number leaving the `**§N**` / `## N.`
shapes on the page, and the current docs still say §N. Findings are
REVIEW only. A number that was added back, or that changed shape in one
commit, is not reported. The check runs only with `enable = true`, and
finds nothing without the lessons page <!-- path-ok: example shapes -->.

## `no-faces`

Reports any kaomoji or text face in a git-tracked file: a token of three
or more characters with at least two kaomoji glyphs, a standalone ASCII
face such as `:)` or `^_^`, or the shrug. A line with `no-faces: allow`
is skipped, and emoji are not checked. It is meant for repos whose
agents use kaomoji in chat and must keep them out of committed text.
`faces_in_text`, in the same module, checks one text, such as a commit
message.

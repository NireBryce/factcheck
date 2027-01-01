# The checks

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

The table below lists every check and fixer, with one sentence on what
each checks and the settings it reads. Each name links to the check's
section after the table, which gives the details. The `pins` check is the
exception: its link leads to [Pins](blocks-mirrors-pins.md#pins).

The table's rows are generated from the check registry, and the last two
columns are written by hand. A newly registered check fails factcheck's
self-check until both cells are filled in (EMPTY HAND CELL) and until it
has a section headed with its backticked name (BROKEN ANCHOR).
`factcheck fix-generated book/src/checks.md` regenerates the table, using
`plugins/checks_tables.py`. Checks that this repository adds through its
own plugins, such as the wiki's `concepts` check, are not part of the
tool and have no row. Bundled plugins, which are off until a config turns
them on, have their own chapter, [Bundled plugins](bundled-plugins.md).

<!-- generated:checks-table -- from the check and fixer registries, by factcheck; change the source, not this table. Hand-written, kept per row: what it checks, settings it reads -->

| check | what it checks | settings it reads |
|---|---|---|
| [`config-keys`](#config-keys) | Reports a config section or key that no check or fixer reads. | the whole config |
| [`conflicts`](#conflicts) | Reports conflict markers that a merge left in a doc. | scope `docs` |
| [`recipes`](#recipes) | Checks that every backticked `just <recipe>` mention names a real recipe. | scope `docs`, `[recipes] justfile` |
| [`commands`](#commands) | Checks that the subcommands the docs mention exist in the program's command tree. | scope `docs`, `[commands] prog` (required), `tree` (`{ file, pattern }` or `{ plugin }` registered with `register_tree`), `table-headings` |
| [`skills`](#skills) | Checks that every skill mention names a real skill directory. | scope `docs`, `[skills] dirs` (default `.agents/skills`) |
| [`skill-files`](#skill-files) | Checks the skill files: their prose, their frontmatter and their length. | `[skills] dirs`, `[recipes] justfile`, `[dates] line`, `[skill-files] allowed-keys, banned-keys, desc-max-words, when-max-words, listing-cap, rooted-prefixes, needs-tags, needs-cue, needs-cue-tag, last-modified, max-lines, max-tokens` |
| [`links`](#links) | Checks that every relative markdown link resolves to a real file or directory. | scope `docs` |
| [`anchors`](#anchors) | Checks that every `#fragment` on a link resolves to a real heading. | scope `docs` |
| [`paths`](#paths) | Reports backticked filenames that name no git-tracked file. | scope `docs`, `[paths] enable, exts, ignore` |
| [`symbol-refs`](#symbol-refs) | Checks that a name given beside a backticked path occurs in that file. | scope `docs`, `[symbol-refs] enable, quoted`, `[paths] exts` |
| [`pins`](blocks-mirrors-pins.md#pins) | Checks that every `[[pins]]` entry resolves to exactly one region of its file. | config `[[pins]]` tables: `id`, `file`, one of `line` / `start` (optional `end`) / `heading` / `portal`, optional `level`, `contains`; tools `pin-gen`, `pin-show` |
| [`mirrors`](#mirrors) | Checks that each mirror's target region holds the same text as its source. | config `[[mirrors]]` tables: `id`, `source` and `target`, each a `file` plus one pin selector (`line`, `start` with optional `end`, `heading` with optional `level`, or `portal`); fixer `fix-mirrors` |
| [`portals`](#portals) | Checks that every text portal holds the text of its portal library file. | config `[portals] dir`; scope `portals` (default `**/*.md`); fixer `fix-portals` |
| [`counts`](#counts) | Checks count claims in prose, such as "all five hosts" or "all twelve services", against actual counts. | scope `docs`, `[counts] noun, classes, source, counters, total-counter, <class>-counter`, counters from plugins |
| [`generated`](#generated) | Checks that every generated region matches what its source produces now. | scope `pages`; regions registered by plugins |
| [`caps`](#caps) | Checks that each page a glob names stays within its word limit. | scope `pages`, `[caps] "<glob>" = <words> \| "<section.key>" \| { words, fix }` |
| [`review-age`](#review-age) | Reports dated review lines that are older than a set number of days. | scope `pages`, `[review-age] pattern, days, files, label, action` |
| [`drift`](#drift) | Lists the docs whose cited files have changed most since the doc's date. | scope `docs`, `[dates] line`, `[drift] enable, top, min-commits, min-dir-depth` |
| [`rules`](#rules) | Checks path-scoped rule files: their frontmatter, their globs and their pointer doc. | `[rules] dir, pointer` |
| [`summaries`](#summaries) | Checks that every file of a kind carries a summary line matching a regex. | `[summaries] dir, suffix, marker, tag, message, exclude-*` |
| [`docrefs`](#docrefs) | Checks cross-references the narrower checks miss, and bare counts. | scope `docs` + skills, scope `pages`, `[skills] dirs`, `[docrefs] agent-module, moved-dirs, count-nouns, exempt` |
| [`issue-refs`](#issue-refs) | Reports a closed issue cited in a sentence that still reads as pending. | scope `docs`, `[issue-refs] enable, repo, all, foreign` |
| [`restatement`](#restatement) | Reports prose, fenced code or sections stated twice across the docs. | scope `docs`, `[siblings] suffix`, `[restatement] enable, min-words, top, siblings, exempt-pairs, code, code-min-lines, code-ratio, paraphrase, paraphrase-min` |
| [`fix-contents`](#fix-contents) | This fixer rewrites or inserts a page's Contents block. | `[dates] line` (to skip the date line when inserting) |
| [`fix-generated`](#fix-generated) | This fixer rewrites generated regions from their sources. | regions registered by plugins; an optional leading `dry-run` word previews the rewrite |
| [`fix-mirrors`](#fix-mirrors) | This fixer copies a mirror's source region over its target. | config `[[mirrors]]`; an optional leading `dry-run` word previews the copy |
| [`fix-portals`](#fix-portals) | This fixer rewrites text portals from the portal library. | config `[portals] dir`; an optional leading `dry-run` word previews the rewrite |
| [`fix-refs`](#fix-refs) | This fixer rewrites references to paths that `git mv` moved. | `[fix-refs] exclude`; a mode, `apply` or `dry-run`, then extra moves as `OLD=NEW` arguments |

<!-- /generated -->


Most conventions a check relies on can be set in the config, and the
defaults are those of the repository factcheck was extracted from. A
few formats are fixed in the code, such as the `## Contents` heading
and the `_Sibling reviewed:` line. A check that enforces one way of
keeping docs, rather than a fact every repository shares, is a bundled
plugin instead, which is off until a config turns it on.

Every check and fixer here works on a repository in any language. A few
defaults fit only the repository factcheck was extracted from, so set
your own. The sections on [`skill-files`](#skill-files), [`paths`](#paths),
[`counts`](#counts), [`drift`](#drift), [`summaries`](#summaries) and
[`docrefs`](#docrefs) say which settings those are.

## `config-keys`

Checks that every section in the config, and every key of a section that
is a table or an array of tables, is one that a check or fixer declares
it reads (`reads=` on `@check` and `@fixer`) or one that factcheck reads
itself (`[plugins]`, `[checks]`, `[scopes]`). A key that a `[caps]`
value names as `section.key` counts as read. A section named after a
check or fixer that declares nothing is skipped. Every finding is a
REVIEW finding, with the closest declared name as a hint.

## `conflicts`

Reports conflict markers that a merge left in a doc: a `<<<<<<<` or
`>>>>>>>` line, with a bare `=======` or diff3 base marker between them.
A `=======` line on its own is not reported, because it is a heading
underline. A finding in prose is hard, and one inside fenced code is a
REVIEW. A fence that shows a conflict on purpose takes
`<!-- conflict-ok: reason -->` on the line before it.

## `recipes`

Checks that every backticked `` `just <recipe>` `` mention names a real
recipe. It handles `just key=value <recipe>` overrides, `mod` module
names, `alias` names, `@` and variadic or exported-parameter recipe
headers, and just's flags and their values.

## `commands`

Checks that a program's subcommands, as the docs mention them, exist in
its command tree. It reads two kinds of mention:

- each backtick span that starts with the configured program name;
- the first backtick span in the first cell of each table row under a
  configured heading.

It walks each mention down a tree read from a static source, and never
runs the program. A word that is not a subcommand where it stands is a
hard finding, and one that exists under another parent is a REVIEW
naming where. A tree source that yields nothing is a finding too. The
check runs only when `prog` is set, and skips a line with
`<!-- command-ok: reason -->`.

## `skills`

Checks that every skill mention, meaning the word "skill" followed or
preceded by a backticked name, names a real skill directory under one of
the `[skills] dirs` entries. An unquoted name after "skill" is not
checked.

## `skill-files`

Checks the skill files under every `[skills] dirs` entry. It applies
four of the lookups above to skill prose: `just` mentions (backticked
anywhere, or bare in fences), skill mentions, relative links, and
repo-rooted backtick paths. It also checks these rules, which apply only
to SKILL.md:

- the frontmatter `name` matches the directory;
- the description is one sentence with no repo paths and no
  parenthetical;
- an optional `when_to_use`, when present, is non-empty and has no repo
  paths;
- description plus `when_to_use` stays under `listing-cap` (1536
  characters);
- each value is plain-YAML-safe and on one line;
- the frontmatter parses as YAML (YAML PARSE reports the parse errors
  the npm `yaml` and `js-yaml` parsers agree on);
- no frontmatter key is outside `allowed-keys` (default: the keys Claude
  Code documents) or inside `banned-keys`;
- a `**Needs:**` line, placed under the H1 with tags from `needs-tags`,
  is present when the body matches `needs-cue`, if that is set;
- the ` ```! ` / `!`backtick`` ` injection syntax is not used.

Two settings depend on your repository:

- `rooted-prefixes` lists the top-level folders whose backticked paths
  are checked: `wiki`, `flake`, `.agents`, `.github` and `scripts`. A
  path under any other folder, such as `src/`, is not checked. To check
  yours, set the whole list, as in
  `rooted-prefixes = ["src", "docs", "scripts"]`.
- `needs-cue` is a regex for commands that your repository guards with
  hooks, such as `needs-cue = "reset --hard"`. A SKILL.md that mentions
  one fails with MISSING TAG unless it has the line
  `**Needs:** bash-guards`. It is empty by default, so no command needs
  the line.

With `last-modified = true`, the `[dates] line` must be the last
non-blank line, and a date older than the file's last commit is a
REVIEW. These are REVIEW findings only: a description over
`desc-max-words` (30), a `when_to_use` over `when-max-words` (40), and a
SKILL.md over `max-lines` (500) or about `max-tokens` (5000, estimated
as characters / 4).

## `links`

Checks that every relative markdown link outside code resolves to a real
file or directory. The link is percent-decoded first, and a link title
is not part of the path.

## `anchors`

Checks that every `#fragment` on a link to a markdown page resolves to a
real heading, slugged the way GitHub renders it, including `-1` dedup
counters.

## `paths`

Reports backticked filenames in the docs that name no git-tracked file.
A name matches by suffix after `./` and `../` are dropped, so
`checks/links.py` finds `factcheck/checks/links.py`. Only names ending in
an extension that `exts` lists are read; the default is `.py`, `.sh`,
`.md`, `.yaml`, `.yml`, `.json`, `.toml` and `.nix`. For other
languages, set the whole list, as in `exts = [".md", ".js", ".ts"]`. Every finding is a
REVIEW finding, because a doc may keep an old name to explain a rename.
The check runs only with `enable = true`, and skips a line with
`<!-- path-ok: reason -->`.

## `symbol-refs`

Checks that a name given beside a backticked path, as in
`` `factcheck/checks/paths.py` (`resolves`, `normalize`) ``, occurs in
that file as a whole word; for a dotted name, each part must occur. The
finding is hard when the file resolves and lacks the name. A missing or
untracked file is left to `paths`. A parenthesis that is not a plain
list of names, or that names a file by its extension (`[paths] exts`),
is treated as prose and skipped. With `quoted = true`, a double-quoted
item, as in `` `AGENTS.md` ("Say which rung you reached") ``, is literal
text the file must contain (MISSING TEXT), with whitespace runs folded
so that a wrapped phrase matches. Each comma-separated item must then be
one quoted literal or one name, or the parenthesis is treated as prose.
The check runs only with `enable = true`, and skips a line with
`<!-- symbol-ok: reason -->`.

## `mirrors`

Checks that each configured mirror's target region holds the same text
as its source region, ignoring blank lines at either end and trailing
whitespace. A side that does not resolve, or a malformed `[[mirrors]]`
table, is a finding of its own. [Text portals, mirrors and
pins](blocks-mirrors-pins.md#text-portals-and-mirrors) shows the syntax.

## `portals`

Checks that every text portal named after a file in the portal library
holds that file's text, ignoring blank lines at either end and trailing
whitespace. Broken markers are a finding, and a library file that no
document marks is a REVIEW. So is a portal whose marker names another file
as its source than the library's (`PORTAL SOURCE`), which is deprecated.
[Text portals, mirrors and
pins](blocks-mirrors-pins.md#text-portals-and-mirrors) shows the syntax.

## `counts`

Checks count claims in prose against the actual counts. It can count
anything the docs give a number for, such as services, packages or
hosts: `[counts] noun` is the word it looks for after the number. The
check reads three forms of claim, shown here with `noun = "services"`
and a class named `web`:

- "all five services";
- "all three web services";
- "two of the three web services".

A class is a word that can come before the noun, for a group you count
separately. This config checks all three forms, against the number of
files in two folders:

```toml
[counts]
noun = "services"
source = "services/"    # where a finding says the real count comes from

[counts.counters]
total = { glob = "services/**/*.yaml" }
web = { glob = "services/web/*.yaml" }
```

With three files in `services/`, a README that says "all five services"
gets this finding:

```text
STALE    README.md:3: 'all five services' says 5 services but services/ defines 3
```

Every counter except `total` is a class. To choose the classes yourself,
list them in `classes`; one that has no counter is a `NO COUNTER`
finding. `noun` is `hosts` unless you set it.

The check ignores case in class and counter names, so the class `Web`
uses the counter `web`. When two counters under `[counts.counters]`
differ only in case, the check uses the last one.

Each counter comes from the first of these that exists: a fixed value
under `[counts.counters]` (`total = 5`), a glob count there
(`total = { glob = "units/*.md" }`), or a function a plugin registers
with `@register_counter('total')` from `factcheck.checks.counts`.
`examples/nixos-plugins/roster.py` is an example of such a plugin: it
counts the hosts that one repository lists in a file. With no counters
configured the check reports nothing. With counters but no `total`, it
reports a `NO COUNTER` finding.

## `generated`

Checks that every registered generated region exists on its home page
and matches what its source produces now. Hand-written columns are kept
per row, and a new row's empty hand-written cell is a finding until
someone fills it in.

## `caps`

Checks that each page a glob names stays at or under its word limit,
counted as `wc -w` counts them (the same count as `siblings`). A limit
is a number, or a `section.key` naming another setting so that the cap
moves with it. The table form `{ words, fix }` also names a command for
the finding to suggest. A limit that resolves to no positive number, a
`fix` that is not a string, or a glob that matches no page is a hard CAP
CONFIG finding.

## `review-age`

Reports dated review lines that are `days` or more days old (default
30). Each line outside fenced code that matches `pattern`, whose named
group `date` holds a YYYY-MM-DD date, is aged. A page's overdue lines
make one REVIEW finding, which names each line by its nearest heading
(or its line number) and adds the configured `action`.

These are hard findings:

- a date in the future, one that is not a real date, or one not in
  YYYY-MM-DD form;
- a pattern that is not a regex string or has no `date` group;
- a watch with no pattern;
- a `days` that is not a whole number of 0 or more;
- a `files` that is not a list;
- an unknown `label`.

The check runs only when a watch sets `pattern`; to configure several
watches, write them as `[[review-age]]`.

## `drift`

Shows where an accuracy pass should start. For each doc, it counts the
commits since the doc's date (the `dates` line, or else the doc's last
commit) under the files and directories the doc cites in backticks or
links, not counting changes to markdown files. A cited directory fewer
than `min-dir-depth` levels deep (default 3) is ignored, so by default
`src/app` is ignored and `src/app/api` is read. If your folders are not
nested that deeply, set `min-dir-depth` to 1 or 2. Every finding is a REVIEW
finding, listed with the docs that have most commits first. A commit
under a cited path is a lead to follow, not a claim that the doc is
wrong. The check runs only with `enable = true`.

## `rules`

Checks path-scoped rule files. A rule's frontmatter must be exactly a
non-empty `paths:` list of quoted globs, every glob must match a
git-tracked file, and the pointer doc must name each rule. A missing
pointer doc is one MISSING POINTER finding.

## `summaries`

Checks that every tracked file under `dir` ending in `suffix` matches
the `marker` regex. It works on any kind of text file. This config requires
every Python file under `src/` to open with a docstring:

```toml
[summaries]
dir = "src/"
suffix = ".py"
marker = '^"""'
tag = "NO DOCSTRING"                      # the finding's tag
message = "the file has no docstring"     # the finding's text
```

Set all three of `dir`, `suffix` and `marker`: with any of them left at
its default, the check finds no files or looks for the wrong line. Files
in `exclude-files`, and paths with a part that starts with `_`, are
skipped.

## `docrefs`

Checks cross-references that the narrower checks miss. It reports:

- a backticked `just agent <helper>` that names no recipe in the
  justfile that `agent-module` names (default
  `.agents/scripts/agent.just`; without that file, none are checked);
- a local `<skills-dir>/<name>` path or an unquoted hyphenated skill mention
  that names no skill directory under any `[skills] dirs` entry (with
  `dirs = []`, none are checked);
- backticked paths under directories that moved, listed in a config
  data table;
- a sentence that names one markdown page and a quoted "…section" the
  page doesn't have;
- BARE COUNT: a number of three or more before a countable noun, at
  most one word apart, because the number goes out of date when someone
  adds or removes an item.

The countable nouns are `files`, `modules`, `subdirectories`, `hosts`,
`recipes` and `skills`. For the things your docs count, set the whole
list, as in `count-nouns = ["services", "packages"]`. BARE COUNT is on
without any config, and it is a hard finding. To turn it off, set
`count-nouns = []`. To leave out some pages, list regexes for their
paths in `exempt`.

A count is not reported when its sentence names that many items, ends
in a colon, carries a date or "as of", or opts out with
`<!-- count-ok: reason -->`.

## `issue-refs`

Reports a closed issue cited in a sentence that still reads as pending,
meaning it contains `tracked in`, `see issue`, `until`, `planned`,
`pending`, `not yet`, `future`, `TODO` or `the ... work`. The check
looks up `issue N`, `#N`, and issue or pull request URLs into the same
repo with `gh`, caches each lookup for the run, and reports REVIEW
findings only. With `all = true`, it reports every closed reference. A
reference whose preceding word names another project (a word with a
hyphen, dot or slash in it, or one listed in `foreign`) is skipped. The
check needs the `gh` capability and prints a skip line without it; a
lookup that `gh` fails is reported once. The check runs only with
`enable = true`, and skips a line with `<!-- issue-ok: reason -->`.

## `restatement`

Reports prose stated twice. It takes the word 8-grams that two docs
share, merges them into spans, and reports the pair once the spans
cover `min-words` words. Fences, H1 lines, Contents blocks, marked
blocks and generated regions are not counted as prose, because the
`portals`, `mirrors` and `generated` checks own those copies.
`<page>` / `<page>-for-agents` sibling pairs are skipped, because they
overlap by design.

It makes two more comparisons:

- Fenced code is compared line by line: two fences in different docs
  are reported when `code-min-lines` lines match, or when `code-ratio`
  of the shorter fence and at least half of `code-min-lines` match.
- With `paraphrase = true`, sections in different docs are compared by the
  words they use, in any order. This finds a passage retold in other
  sentences, which shares too few runs of 8 words for the first
  comparison. It is off by default, because two sections on one topic can
  use the same words without repeating each other.

These are all the `[restatement]` settings. Each has its default value
here, except `enable` and `paraphrase`, which are off by default:

```toml
[restatement]
enable = true
min-words = 12          # prose: report two docs sharing this many words
code = true             # compare fenced code
code-min-lines = 10
code-ratio = 0.8
paraphrase = true
paraphrase-min = 0.45   # report two sections at this score or above
top = 15                # the most pairs each comparison reports
siblings = false        # true also compares <page> / <page>-for-agents pairs
exempt-pairs = []       # [regex, regex] pairs of file paths to leave out
```

The paraphrase comparison gives each pair of sections a similarity score
from 0 to 1. A short summary of a long section scores low, so a clean run
does not rule out every summary. The wiki's guide
[Finding retold passages](../../wiki/guides/finding-retold-passages.md)
says how the score is computed and which text is left out, shows a
finding, and says how to choose `paraphrase-min`.

A pair of files that `exempt-pairs` matches is left out of all three
comparisons.

Findings are REVIEW only, most-overlapping first, except a malformed
`exempt-pairs`, which is a hard BAD CONFIG finding. The check runs only
with `enable = true`.

## `fix-portals`

This fixer rewrites the named files' text portals from the portal
library and prints each file it rewrote, and a line for each portal with a
deprecated source that it changed or removed. It exits 1 on a file with
broken markers or one that is not UTF-8, and 2 on a bad config or a
missing file. A leading `dry-run` word, as in
`factcheck fix-portals dry-run <file...>`, prints what it would rewrite,
with each portal's new text, and writes nothing. `dry-run` anywhere after
the first argument is a usage error unless the first is `dry-run` too, as it is
for `fix-mirrors` and
`fix-generated`; write `./dry-run` to name a file that is called that.

## `fix-contents`

This fixer rewrites a page's Contents block in place, or inserts one
just above the first `##` heading. It replaces only the list of links,
never the prose around it.

## `fix-generated`

This fixer rewrites every registered region on the named pages from its
source, keeping hand-written cells per row. It prints any hand-written
text that a dropped row carried, and exits 1 while any `generated`
finding remains, such as an empty hand-written cell. A leading `dry-run`
word, as in `factcheck fix-generated dry-run <page>`, prints the same
notes, with each stale region's new text, and writes nothing: which rows
keep their hand-written cells, and which rows drop, is decided at
rewrite time, and the dry run shows both. A region whose source reads
another region that the same run would rewrite is previewed from the text
on disk, so its preview can differ from what is written.

## `fix-mirrors`

This fixer copies each named mirror's source region over its target;
`all` names every mirror. It prints each target it rewrote, and exits 1
on an unknown mirror or one that does not resolve. A leading `dry-run`
word, as in `factcheck fix-mirrors dry-run <id>`, prints what it would
copy and writes nothing. No mirror can have the id `dry-run` or `all`.

## `fix-refs`

This fixer runs after `git mv` and rewrites references to the moved
paths in every tracked text file:

- markdown links, made relative again from the linking file's new
  location;
- reference definitions;
- bare repo paths in prose, code and scripts.

It works out whole-directory moves itself. Paths that a program builds
from pieces, and code in moved scripts that depends on directory depth,
are printed as `REVIEW` lines instead of rewritten.
`factcheck fix-refs dry-run` lists what would change.

# factcheck

<!-- block:llm-notice-full -- from .agents/blocks/llm-notice-full.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice-full -->

factcheck checks that a project's documentation still matches the
repository it describes.

This README is the reference: every command, check and config key. For
an introduction, read [the book](book/src/introduction.md), a short
guide whose walk-through builds a small repository and runs factcheck
on it, and whose later chapters keep copied text in step and generate a
table. Longer guides, such as rolling factcheck out on an existing
repository and writing a plugin, are in [the wiki](wiki/00-INDEX.md).

## What factcheck does

factcheck reads markdown files, extracts the claims in them that can be
checked, and compares each claim with the repository. It reports the
claims that no longer match. The claims it checks include link
targets, mentions of `just` recipes, page layout conventions, and
statements about a set of things, such as "all five hosts" or a table
listing every script. It compares them with the filesystem, a justfile,
skill directories, or any other source a plugin can read.

When someone renames or deletes a file, or changes a config value, git
does not check the prose that mentions it. Without factcheck, a stale
mention stays until a reader notices it. factcheck finds those mentions.

It uses only the Python standard library (3.11 or newer) and runs
straight from a checkout with no install step. That lets it run in
pre-commit hooks, in CI, and in minimal environments without a package
manager. It was extracted from a documentation checker in a large NixOS
configuration repository, and most of the design choices described
below were made in response to bugs found there.

## Status: experimental -- review findings, and review the checks, before trusting either

factcheck is young (extracted on 2026-10-30), and its interfaces are
still changing: config keys, the plugin registry and the format of
findings may all change. In practice this means:

- **Read a finding before acting on it.** The checks are heuristics that
  read prose. A hard finding (one that fails the run) usually means
  something is wrong, but the check can be mistaken. A REVIEW finding
  never fails the run; it marks a line for a person to read and decide
  about.
- **Check that each check's settings fit your repository before making
  anything depend on it.** The defaults come from the repository
  factcheck was extracted from. A check whose defaults don't match your
  layout may find nothing to compare, and then passes without checking
  anything. Read each check's entry in [The checks](#the-checks) and set
  its settings. The checks for page conventions (Contents blocks, date
  lines, paired pages) are [bundled plugins](#bundled-plugins), which
  stay off until your config turns them on. A check that only makes
  sense for your repository belongs in a [plugin](#plugins) kept in
  your repository.
- **Install a fixed commit, or keep a copy in your repository.** If your
  CI installs whatever is on factcheck's `main` branch, every change to
  factcheck reaches your CI as soon as it is merged there. A fixed
  commit lets you choose when to update;
  [Using factcheck in a repository](#using-factcheck-in-a-repository)
  shows how.

Before factcheck replaced the checker it was extracted from, both were
run on that checker's repository and produced identical findings
([Provenance](#provenance-parity-with-check_docspy)). That shows the
checks work on that repository. It cannot show how well they fit yours,
or how stable the settings and the plugin API will stay.

## Quickstart

On a machine without nix, install it like any other Python tool. Since
it has no dependencies, this is the only step:

```sh
pipx install git+https://github.com/NireBryce/factcheck@main
# or: pip install --user git+https://github.com/NireBryce/factcheck@main
```

With nix, `nix run github:NireBryce/factcheck/main -- check` runs it
without installing. Both commands name the `main` branch, which holds
the promoted, known-good versions. Keep the branch in the URL: without
it, you get `experimental`, the default branch, where new work lands
first.

The examples in this README run the installed `factcheck` command. In
a clone of this repository, `./bin/factcheck` runs the same command
with no install step.

Common commands:

```sh
factcheck check                  # every check the config turns on, against the current directory
factcheck                        # the same as `factcheck check`
factcheck check /path/to/repo    # check another directory; a single check takes one too
factcheck links --root .         # one check
factcheck checks                 # list what's registered
factcheck links --help           # one command's usage and what it does
factcheck fix-contents PAGE.md   # a fixer, which edits files instead of reporting
factcheck fix-generated PAGE.md  # rewrite generated regions from their sources
factcheck fix-refs dry-run       # after `git mv`: list the references it would rewrite
factcheck fix-mirrors all        # copy every mirror's source region over its target
factcheck fix-blocks PAGE.md     # rewrite a page's blocks from the block library
factcheck pin-show               # where each configured pin resolves today
```

Fixers edit files, and checks only report. Generated
regions, mirrors, the block library and pins are ways to keep text that
appears in more than one place correct.
[Marked blocks and mirrors](#marked-blocks-and-mirrors) and
[Pins](#pins) explain them, and the book's chapter
[Keeping copies in step](book/src/keeping-copies-in-step.md) shows each
one on a small repository.

A run prints one line per finding and exits with status 1 when any
finding is a hard one. This run is from a repository whose
`CONTRIBUTING.md` holds a stale copy of a block from its block library <!-- path-ok: a file of the example repository, not of this one -->
(see [Marked blocks and mirrors](#marked-blocks-and-mirrors)):

```text
$ factcheck check
BLOCK DRIFT  CONTRIBUTING.md: block 'before-push' (lines 4-4) differs from the library file, first at block line 1 column 11 (library 'Run `make test` before you push.', here 'Run `make check` before you push.'); edit the library file, then run `factcheck fix-blocks CONTRIBUTING.md`
REVIEW   docs/blocks: library block 'no-secrets' is not marked in any file of the blocks scope
$ echo $?
1
$ factcheck fix-blocks CONTRIBUTING.md
updated  CONTRIBUTING.md (before-push)
$ factcheck check
REVIEW   docs/blocks: library block 'no-secrets' is not marked in any file of the blocks scope
check: only REVIEW findings (heuristic, needs a human look) -- not failing on those alone
$ echo $?
0
```

[Findings](#findings) explains the tags and exit statuses.

The checks read named sets of files, called scopes. The `docs` scope
holds the files whose claims the checks test (links, recipe mentions,
counts and the like). The `pages` scope holds the files that must
follow the page layout conventions (Contents blocks, date lines, paired
pages). The settings column of each check's row in
[The checks](#the-checks) names the scope it reads. Without a config
file, both scopes include every markdown file under the root, except
symlinks, files inside symlinked directories, and `.git`. Most real
repositories set the scopes in a config file:

```toml
# .agents/factcheck
[scopes]
docs = ["docs/**/*.md", "README.md", "CONTRIBUTING.md"]
pages = ["docs/**/*.md"]
# remove paths from every scope; `<scope>-exclude` removes them from one:
exclude = ["**/generated/**"]

[recipes]
justfile = "Justfile"

[checks]
# turning a check off is recorded here; a name that matches no check
# is an error, as it is for --skip
disabled = []

[plugins]
bundled = ["contents", "dates"]   # bundled plugins to turn on
load = ["plugins/my-checks.py"]
```

The config file is `<root>/.agents/factcheck`, written in TOML, which
Python's standard library reads, so the config adds no dependency.
`--config PATH` reads a config kept somewhere else instead, such as
outside the repository being checked. An older location,
`factcheck.toml` at the repository root, is still read when <!-- path-ok: the legacy name, the sentence is about it -->
`.agents/factcheck` does not exist. Scope patterns and excludes are
globs: `**/` matches any number of directories, `*` and `?` match
within one path segment, `{a,b}` matches either alternative, and square
brackets are matched literally.

Plugins are turned on and off only in this file. A plugin module runs
only when `[plugins] load` lists it, and a bundled plugin only when
`[plugins] bundled` lists it, so removing it from the list turns it
off. `[checks] disabled` and `--skip` can still leave a loaded check
out of a run.

## Using factcheck in a repository

Pin factcheck to one commit, so a change merged here reaches your
repository only when you move the pin. With nix, add it as a flake
input; `flake.lock` records the commit, and `nix flake update factcheck`
moves it:

```nix
inputs.factcheck = {
  url = "github:NireBryce/factcheck/main";
  inputs.nixpkgs.follows = "nixpkgs";
};
# the command is factcheck.packages.${system}.default
```

Without nix, name the commit in the install URL:

```sh
pipx install git+https://github.com/NireBryce/factcheck@<commit>
```

To run the checks before every commit, call factcheck from a git hook.
A hook runs at the top of the working tree, so `check` needs no
`--root`. Save this as `.githooks/pre-commit`, make it executable, and <!-- path-ok: a file in the consuming repository -->
turn it on with `git config core.hooksPath .githooks`:

```sh
#!/bin/sh
exec factcheck check
```

In GitHub Actions, install the pinned commit and run `check`. Fetch the
full history, because some checks read when files last changed:

```yaml
jobs:
  docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v7
        with:
          python-version: '3.11'
      - run: pip install git+https://github.com/NireBryce/factcheck@<commit>
      - run: factcheck check
```

## The checks

The table below lists every check and fixer, with one sentence on what
each checks and the settings it reads. Each name links to the check's
subsection after the table, which gives the details. The `pins` check is
the exception: its link leads to [Pins](#pins).

The table's rows are generated from the check registry, and the last two
columns are written by hand. A newly registered check fails factcheck's
self-check until both cells are filled in (EMPTY HAND CELL) and until it
has a subsection headed with its backticked name (BROKEN ANCHOR).
`factcheck fix-generated README.md` regenerates the table, using
`plugins/readme_checks_table.py`. Checks that this repository adds
through its own plugins, such as the wiki's `concepts` check, are not
part of the tool and have no row. Bundled plugins, which are off until
a config turns them on, have their own table under
[Bundled plugins](#bundled-plugins).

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
| [`pins`](#pins) | Checks that every `[[pins]]` entry resolves to exactly one region of its file. | config `[[pins]]` tables: `id`, `file`, one of `line` / `start` (optional `end`) / `heading` / `block`, optional `level`, `contains`; tools `pin-gen`, `pin-show` |
| [`mirrors`](#mirrors) | Checks that each mirror's target region holds the same text as its source. | config `[[mirrors]]` tables: `id`, `source` and `target`, each a `file` plus one pin selector (`line`, `start` with optional `end`, `heading` with optional `level`, or `block`); fixer `fix-mirrors` |
| [`blocks`](#blocks) | Checks that every marked block holds the text of its block library file. | config `[blocks] dir`; scope `blocks` (default `**/*.md`); fixer `fix-blocks` |
| [`counts`](#counts) | Checks count claims in prose, such as "all five hosts", against actual counts. | scope `docs`, `[counts] noun, classes, source, counters, total-counter, <class>-counter`, counters from plugins |
| [`generated`](#generated) | Checks that every generated region matches what its source produces now. | scope `pages`; regions registered by plugins |
| [`caps`](#caps) | Checks that each page a glob names stays within its word limit. | scope `pages`, `[caps] "<glob>" = <words> \| "<section.key>" \| { words, fix }` |
| [`review-age`](#review-age) | Reports dated review lines that are older than a set number of days. | scope `pages`, `[review-age] pattern, days, files, label, action` |
| [`drift`](#drift) | Lists the docs whose cited files have changed most since the doc's date. | scope `docs`, `[dates] line`, `[drift] enable, top, min-commits, min-dir-depth` |
| [`rules`](#rules) | Checks path-scoped rule files: their frontmatter, their globs and their pointer doc. | `[rules] dir, pointer` |
| [`summaries`](#summaries) | Checks that every file of a kind carries a summary line matching a regex. | `[summaries] dir, suffix, marker, tag, message, exclude-*` |
| [`docrefs`](#docrefs) | Checks cross-references the narrower checks miss, and bare counts. | scope `docs` + skills, scope `pages`, `[skills] dirs`, `[docrefs] agent-module, moved-dirs, count-nouns, exempt` |
| [`issue-refs`](#issue-refs) | Reports a closed issue cited in a sentence that still reads as pending. | scope `docs`, `[issue-refs] enable, repo, all, foreign` |
| [`restatement`](#restatement) | Reports prose, fenced code or sections stated twice across the docs. | scope `docs`, `[siblings] suffix`, `[restatement] enable, min-words, top, siblings, exempt-pairs, code, code-min-lines, code-ratio, paraphrase, paraphrase-min` |
| [`fix-blocks`](#fix-blocks) | This fixer rewrites marked blocks from the block library. | config `[blocks] dir` |
| [`fix-contents`](#fix-contents) | This fixer rewrites or inserts a page's Contents block. | `[dates] line` (to skip the date line when inserting) |
| [`fix-generated`](#fix-generated) | This fixer rewrites generated regions from their sources. | regions registered by plugins |
| [`fix-mirrors`](#fix-mirrors) | This fixer copies a mirror's source region over its target. | config `[[mirrors]]` |
| [`fix-refs`](#fix-refs) | This fixer rewrites references to paths that `git mv` moved. | `[fix-refs] exclude`; a mode, `apply` or `dry-run`, then extra moves as `OLD=NEW` arguments |

<!-- /generated -->


Most conventions a check relies on can be set in the config, and the
defaults are those of the repository factcheck was extracted from. A
few formats are fixed in the code, such as the `## Contents` heading
and the `_Sibling reviewed:` line. A check that enforces one way of
keeping docs, rather than a fact every repository shares, is a bundled
plugin instead, which is off until a config turns it on.

### `config-keys`

Checks that every section in the config, and every key of a section that
is a table or an array of tables, is one that a check or fixer declares
it reads (`reads=` on `@check` and `@fixer`) or one that factcheck reads
itself (`[plugins]`, `[checks]`, `[scopes]`). A key that a `[caps]`
value names as `section.key` counts as read. A section named after a
check or fixer that declares nothing is skipped. Every finding is a
REVIEW finding, with the closest declared name as a hint.

### `conflicts`

Reports conflict markers that a merge left in a doc: a `<<<<<<<` or
`>>>>>>>` line, with a bare `=======` or diff3 base marker between them.
A `=======` line on its own is not reported, because it is a heading
underline. A finding in prose is hard, and one inside fenced code is a
REVIEW. A fence that shows a conflict on purpose takes
`<!-- conflict-ok: reason -->` on the line before it.

### `recipes`

Checks that every backticked `` `just <recipe>` `` mention names a real
recipe. It handles `just key=value <recipe>` overrides, `mod` module
names, `alias` names, `@` and variadic or exported-parameter recipe
headers, and just's flags and their values.

### `commands`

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

### `skills`

Checks that every skill mention, meaning the word "skill" followed or
preceded by a backticked name, names a real skill directory under one of
the `[skills] dirs` entries. An unquoted name after "skill" is not
checked.

### `skill-files`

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
  is present when the body matches `needs-cue`;
- the ` ```! ` / `!`backtick`` ` injection syntax is not used.

With `last-modified = true`, the `[dates] line` must be the last
non-blank line, and a date older than the file's last commit is a
REVIEW. These are REVIEW findings only: a description over
`desc-max-words` (30), a `when_to_use` over `when-max-words` (40), and a
SKILL.md over `max-lines` (500) or about `max-tokens` (5000, estimated
as characters / 4).

### `links`

Checks that every relative markdown link outside code resolves to a real
file or directory. The link is percent-decoded first, and a link title
is not part of the path.

### `anchors`

Checks that every `#fragment` on a link to a markdown page resolves to a
real heading, slugged the way GitHub renders it, including `-1` dedup
counters.

### `paths`

Reports backticked filenames in the docs that name no git-tracked file.
A name matches by suffix after `./` and `../` are dropped, so
`checks/links.py` finds `factcheck/checks/links.py`. Every finding is a
REVIEW finding, because a doc may keep an old name to explain a rename.
The check runs only with `enable = true`, and skips a line with
`<!-- path-ok: reason -->`.

### `symbol-refs`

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

### `mirrors`

Checks that each configured mirror's target region holds the same text
as its source region, ignoring blank lines at either end and trailing
whitespace. A side that does not resolve, or a malformed `[[mirrors]]`
table, is a finding of its own.

### `blocks`

Checks that every marked block named after a file in the block library
holds that file's text, ignoring blank lines at either end and trailing
whitespace. Broken markers are a finding, and a library file that no
document marks is a REVIEW.

### `counts`

Checks count claims in prose, such as "all five hosts", "all three nixos
hosts" or "two of the three nixos hosts", against the actual counts.

The `counts` check compares claims with counters: one named `total`,
plus one per entry in `[counts] classes` (default `nixos` and `darwin`).
Each counter comes from the first of these that exists: a fixed value
under `[counts.counters]` (`total = 5`), a glob count there
(`total = { glob = "units/*.md" }`), or a function a plugin registers
with `@register_counter('total')` from `factcheck.checks.counts`.
`examples/nixos-plugins/roster.py` registers its counters this way; it
reads a hosts file directly, without evaluating any Nix. With no
counters configured the check reports nothing. If some counters are
configured but one it needs is missing, it reports a `NO COUNTER`
finding naming the missing one.

### `generated`

Checks that every registered generated region exists on its home page
and matches what its source produces now. Hand-written columns are kept
per row, and a new row's empty hand-written cell is a finding until
someone fills it in.

### `caps`

Checks that each page a glob names stays at or under its word limit,
counted as `wc -w` counts them (the same count as `siblings`). A limit
is a number, or a `section.key` naming another setting so that the cap
moves with it. The table form `{ words, fix }` also names a command for
the finding to suggest. A limit that resolves to no positive number, a
`fix` that is not a string, or a glob that matches no page is a hard CAP
CONFIG finding.

### `review-age`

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

### `drift`

Shows where an accuracy pass should start. For each doc, it counts the
commits since the doc's date (the `dates` line, or else the doc's last
commit) under the files and directories the doc cites in backticks or
links, not counting changes to markdown files. Every finding is a REVIEW
finding, listed with the docs that have most commits first. A commit
under a cited path is a lead to follow, not a claim that the doc is
wrong. The check runs only with `enable = true`.

### `rules`

Checks path-scoped rule files. A rule's frontmatter must be exactly a
non-empty `paths:` list of quoted globs, every glob must match a
git-tracked file, and the pointer doc must name each rule. A missing
pointer doc is one MISSING POINTER finding.

### `summaries`

Checks that every tracked file under `dir` ending in `suffix` matches
the `marker` regex (default: `# package summary:` on package modules).
Files in `exclude-files`, and paths with a part that starts with `_`,
are skipped.

### `docrefs`

Checks cross-references that the narrower checks miss. It reports:

- a backticked `just agent <helper>` that names no recipe in the
  justfile that `agent-module` names;
- a `<skills-dir>/<name>` path, or an unquoted hyphenated skill mention,
  that names no skill directory under any `[skills] dirs` entry (with
  `dirs = []`, none are checked);
- backticked paths under directories that moved, listed in a config
  data table;
- a sentence that names one markdown page and a quoted "…section" the
  page doesn't have;
- BARE COUNT: a number of three or more before a countable noun, at
  most one word apart.

A count is not reported when its sentence names that many items, ends
in a colon, carries a date or "as of", or opts out with
`<!-- count-ok: reason -->`.

### `issue-refs`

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

### `restatement`

Reports prose stated twice. It takes the word 8-grams that two docs
share, merges them into spans, and reports the pair once the spans
cover `min-words` words. Fences, H1 lines, Contents blocks, marked
blocks and generated regions are not counted as prose, because the
`blocks`, `mirrors` and `generated` checks own those copies.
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
from 0 to 1 (tf-idf cosine similarity). A word that few sections use
raises the score more than a word that many use. The comparison reads
sections and words this way:

- A section is the text under one `##` to `######` heading, up to the next
  heading of any level. Sections with fewer than 15 distinct words are
  left out, and so is text under a `#` heading or above the first heading.
- Backticked text and common words such as "the" are ignored. The endings
  `-ing`, `-es`, `-ed` and `-s` are trimmed where at least four letters
  remain, so "loads" matches "loaded".

A short summary of a long section scores low, so a clean run does not rule
out every summary.

A pair of files that `exempt-pairs` matches is left out of all three
comparisons. The wiki's guide
[Finding retold passages](wiki/guides/finding-retold-passages.md) shows a
finding, says how to choose `paraphrase-min`, and lists what the
comparison misses.

Findings are REVIEW only, most-overlapping first, except a malformed
`exempt-pairs`, which is a hard BAD CONFIG finding. The check runs only
with `enable = true`.

### `fix-blocks`

This fixer rewrites the named files' library blocks from the block
library and prints each file it rewrote. It exits 1 on a file with
broken markers or one that is not UTF-8, and 2 on a bad config or a
missing file.

### `fix-contents`

This fixer rewrites a page's Contents block in place, or inserts one
just above the first `##` heading. It replaces only the list of links,
never the prose around it.

### `fix-generated`

This fixer rewrites every registered region on the named pages from its
source, keeping hand-written cells per row. It prints any hand-written
text that a dropped row carried, and exits 1 while any `generated`
finding remains, such as an empty hand-written cell.

### `fix-mirrors`

This fixer copies each named mirror's source region over its target;
`all` names every mirror. It prints each target it rewrote, and exits 1
on an unknown mirror or one that does not resolve.

### `fix-refs`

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

## Bundled plugins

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

`factcheck fix-generated README.md` regenerates this table too, and
each name links to the plugin's subsection after it.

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

### `contents`

Checks that a page's `## Contents` list matches the page's own headings,
and that every page that should have one has one: a page with at least
`min-headings` `##` headings (default 1) that is not exempt.

### `dates`

Checks that the `_Last modified: YYYY-MM-DD_` line exists right after
the title, in exactly the configured shape, and names a real date that
is not in the future. `[dates.scopes]` maps more scopes to a position:
`top` (after the title, the default for `pages`) or `bottom` (the last
non-blank line, for files such as skills). A scope that `[dates.scopes]`
doesn't list, other than `pages`, is not checked.

### `siblings`

Checks `<page>-for-agents.md` pairs. It reports:

- a sibling with no source page;
- a long source with no sibling, unless its first section is
  `## Quick facts`;
- a sibling older than its source, unless a dated reviewed-line says
  why;
- a sibling over its word budget (REVIEW only);
- a page of a pair that does not name the other's filename.

### `lessons-index`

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

### `history`

Reports lesson numbers that left the lessons index but are still cited
elsewhere: git history shows the number leaving the `**§N**` / `## N.`
shapes on the page, and the current docs still say §N. Findings are
REVIEW only. A number that was added back, or that changed shape in one
commit, is not reported. The check runs only with `enable = true`, and
finds nothing without the lessons page <!-- path-ok: example shapes -->.

### `no-faces`

Reports any kaomoji or text face in a git-tracked file: a token of three
or more characters with at least two kaomoji glyphs, a standalone ASCII
face such as `:)` or `^_^`, or the shrug. A line with `no-faces: allow`
is skipped, and emoji are not checked. It is meant for repos whose
agents use kaomoji in chat and must keep them out of committed text.
`faces_in_text`, in the same module, checks one text, such as a commit
message.

## Findings

Each finding prints as one line: `TAG  path: message`. Files are named
relative to the repository root, in the path and in the message, so the
same finding prints the same line in every checkout. A finding from a
heuristic that cannot be sure is tagged `REVIEW` and never fails a run
by itself; the output says when REVIEW findings were present, so they
are not missed. Every other finding is a hard finding and makes the run
exit with status 1.

Exit status 2 means factcheck could not run. The causes include:

- a usage error: an unknown flag or command, a flag missing its value,
  an unexpected extra argument, a fixer or pin tool given arguments it
  cannot use, or a root that is not a directory;
- a config file that cannot be used: a `--config` path that names no
  file, text that is not valid TOML, a `[plugins] load` entry that is
  not a file, a `[plugins] paths` entry that is not a directory, or a
  name in `[checks] disabled` that matches no check;
- a check run by name while `--skip` or `[checks] disabled` switches it
  off;
- `rules`, `summaries`, `no-faces` or `history`, which read git-tracked
  files, being run outside a git checkout (`paths`, `symbol-refs`,
  `drift`, `lessons-index` and `skill-files`' date check report a
  REVIEW finding there instead);
- a file a check reads as text that is not UTF-8 (`blocks`, `caps`,
  `review-age`, `drift` and `lessons-index` read some files with
  undecodable bytes replaced, and `no-faces` skips such files);
- a plugin check returning something other than `Finding` objects.

The message names a file that is not UTF-8 when the check read it
through `factcheck.textfile.read_text` (see [Plugins](#plugins)). The
message says which of these happened and names the check; it never
prints a traceback. After the findings, factcheck prints one
`-> TAG: see <advice>` line for each piece of fix advice the findings
carry, listing the tags it applies to. A finding that carries no advice
adds no such line.

`--skip=a,b` leaves the named checks out of `check` and says so in the
output. Write it with `=`: `--skip a,b` is an unknown flag. A `--skip`
name that matches no check is an error, so a misspelled name is
reported instead of being ignored. A check that needs the `nix` or
`gh` program runs only when that program is on `PATH`; without it, the
check is skipped and the output says so. A plugin check declares this
with `needs=("nix",)`; a name other than `nix` or `gh` is never
available.

## Pins

Tests and tools outside the docs sometimes need to refer to a specific
region of a document. A line number stops pointing at the region after
any edit above it. A pin identifies the region by its structure instead, with one
`[[pins]]` entry per region in the config file:

```toml
[[pins]]
id = "install-steps"
file = "README.md"
start = "## Install"
end = "## Uninstall"
contains = "pipx install"   # optional: this text must be inside the region
```

A pin takes exactly one selector: `line = N` (one line), `start` with
an optional `end`, `heading` with an optional `level`, or `block`.
`start` and `end` match any line that contains the text; each must match
exactly one line (`end` is searched after `start`), and the region
includes both lines. `heading` (with an optional `level`) selects a
section the same way a markdown renderer nests headings; a heading
inside a fenced code block is never matched. `block` selects the lines
between two marker comments, described under [Marked blocks and
mirrors](#marked-blocks-and-mirrors). The `pins` check reports a hard
finding when a pin no longer resolves, when it matches more than one
place (AMBIGUOUS PIN; it never uses the first match), or when its
`contains` text is gone, so a pin whose region was moved or rewritten
fails the run instead of pointing at the wrong text. You can generate
pins from the current file (`--write` adds them to the config) and show
where existing pins resolve:

```sh
factcheck pin-gen README.md --id install-steps --heading Install
factcheck pin-show              # one line per pin: "id file:lo-hi" and the region's first non-blank line
```

`pin-show` exits 1 when any pin does not resolve, so a script can
detect a pin that no longer points anywhere. Without `--contains`,
`pin-gen` sets the pin's `contains` to the region's first non-blank
line, or, for a `heading` pin, the first non-blank line under the
heading.

## Marked blocks and mirrors

The book's [Keeping copies in step](book/src/keeping-copies-in-step.md)
chapter runs these, and pins, on a small repository; the wiki's
[guide](wiki/guides/keeping-copies-in-step.md) says when to use which.

Marked blocks and mirrors keep a passage that appears in more than one
file identical: factcheck reports a copy that differs, and a fixer
rewrites it. A marked block is a region of a file between two marker
comments. The markers render as nothing in markdown and do nothing in
code:

```md
<!-- block:write-plainly -- copied from AGENTS.md; edit it there -->

The block's text.

<!-- /block:write-plainly -->
```

A marker line starts with a comment leader (`<!--`, `#`, `//`, `/*`, `;`
or `--`), so the same syntax works in markdown, Python, shell, TOML, Nix,
C and SQL: `# block:name` and `# /block:name` in a shell script. In a
markdown file only the `<!--` form counts, because `# block:name` there is
a heading. Text after the name is a note for readers. A name appears once
per file. In a markdown file, a marker inside a fenced code block is not read as
a marker, so the example above is not a real block. A pin's
`block = "name"` selector resolves to the lines between the markers.

A mirror declares that one region of a file is a copy of another, and
the `mirrors` check reports the copy when it differs from the original. Each
`[[mirrors]]` entry names a `source` and a `target`, each a file plus one
pin selector:

```toml
[[mirrors]]
id = "write-plainly"
source = { file = "AGENTS.md", block = "write-plainly" }
target = { file = "wiki/style-guide.md", block = "write-plainly" }
```

The `mirrors` check compares the two regions, ignoring blank lines at
their edges and trailing whitespace, and reports `MIRROR DRIFT` with the
first differing line when they differ. Edit the source, then copy it
over the target:

```sh
factcheck fix-mirrors write-plainly   # or `all`
```

Use `block` selectors on both sides where you can. A heading or a
`start`/`end` pair includes its own boundary lines, so the source's
heading would have to match the target's too.

A block library is a directory that holds one shared passage per file,
and the `blocks` check compares every marked copy with its file. Name
the directory, and mark the passage wherever it should
appear:

```toml
[blocks]
dir = "docs/blocks"          # docs/blocks/write-plainly.md is block write-plainly
```

The `blocks` check reads the files in the `blocks` scope (default
`**/*.md`; set `[scopes] blocks` to include code files) and reports
`BLOCK DRIFT` for each block whose name is a library file and whose text
differs from it. Blocks with other names are left to mirrors. A library
file that no document marks is a REVIEW finding (`library block 'name'
is not marked in any file of the blocks scope`). Edit the library
file, then rewrite the copies:

```sh
factcheck fix-blocks AGENTS.md wiki/style-guide.md
```

`fix-blocks` replaces only the lines between the markers and keeps the
markers, including any note on the opening one, so there is no need to
delete the old text first. To add a library block to a new page, write
the two markers with nothing between them and run `fix-blocks` on the
page; it fills in the text. A file whose copies already match is left
unchanged. The `blocks` check never writes, and nothing runs
`fix-blocks` for you: a stale copy fails `factcheck check` until you
run the fixer.

The library text is copied as written, so a block inside a code file
needs a library file whose lines already carry that language's comment
leader.

Every file directly in the library whose name does not start with `.`
must be UTF-8 text; any other file there,
such as an image, is a `BAD BLOCKS` finding. A document in the scope
that is not UTF-8 is still checked, but `fix-blocks` will not rewrite it.

## Plugins

A plugin is a Python module that registers checks when it is imported.
List it in the config by its path relative to the repository root:

```toml
[plugins]
load = ["plugins/my-checks.py"]
paths = ["scripts/lib"]   # optional: directories plugins import from
```

A plugin's own directory is put first on `sys.path` before it loads,
so a plugin can be split across files. `paths` adds more repository
directories to `sys.path`, once each and before any plugin loads, for
code a plugin shares with the rest of the repository, such as a parser
that both a check and a script import. Entries resolve against the
root; an absolute one is used as given. A module beside a plugin
therefore shadows a same-named one in `paths`. A value that isn't a
list of strings, or an entry that isn't a directory, stops the run with
exit 2 and names it.

```python
# plugins/my-checks.py -- a complete minimal plugin
from factcheck.findings import Finding
from factcheck.registry import check

@check('my-roster', needs=(),          # needs=("nix",) if it runs nix
       reads={'my-roster': ('file',)})  # the config keys it reads
def check_my_roster(root, cfg):
    ...
    return [Finding('MY TAG', rel_path, "what's wrong")]
```

`reads` declares the config keys the check reads, as
`{section: (key, ...)}`. The `config-keys` check reports any section or
key in the config that no check declares, so a misspelled key is
reported instead of being ignored while the check uses its default. A key may be an `fnmatch` pattern,
such as `'*-counter'`, or `'*'` for a section whose keys are names the
user picks. A check that leaves `reads` out declares nothing, and
`config-keys` then accepts any key in the section named after the check.
`@fixer` takes the same `reads` argument.

A check must return an iterable of `Finding` objects, which is empty
when there is nothing to report. Read files with
`factcheck.textfile.read_text(path)`: it decodes UTF-8 whatever the
locale, and for a file that is not UTF-8 text it raises `NotText`, so the
run stops with exit status 2 and a message naming the file. `NotText` is
a `UnicodeDecodeError`, so a plugin that catches that to skip binary
files still works. A plugin that uses `Path.read_text()` gets the same
exit status, but the message cannot name the file. Returning a plain
string, or `None` because of a forgotten `return`, stops the run with
exit status 2 and a message naming the check. If a helper must run where factcheck is not
importable, such as a git hook module, have it return its own tuples or
strings, and convert them to `Finding` objects in the plugin.

Pass `review=True` to `Finding` when the check can be wrong; that makes
it a REVIEW finding, which never fails a run. Pass `see='...'` to attach
advice, which the run prints once after the findings.
[Writing a plugin](wiki/guides/writing-a-plugin.md) covers both.

Plugins and their tests may import `factcheck.findings`,
`factcheck.registry`, `factcheck.fixers`, `factcheck.mdcore`,
`factcheck.textfile` and `factcheck.testing`. These are the public API:
a signature change in them is announced in the PR. Other modules, such
as `factcheck.genregions` and `factcheck.checks.counts`, may change
without notice.

A registered check gets a subcommand with `--help`, a place in the
output order of `check`, and `--skip` support, with no step beyond
registering it. Loading a plugin module a second time replaces its checks rather than registering
them twice, so a caller can re-run the tool in the same process.
`plugins/example/pending-decisions.py` is the smallest real example.
Fixers register through `factcheck.fixers` and are never run by
`check`: fixers rewrite files, while checks only report. A fixer that a
plugin registers runs by name like a built-in one: for a command name it
does not know, the command line loads the plugins of the current
directory, or of `--root`, before it looks the name up.
A plugin can also register a generated region with
`factcheck.genregions`, which the `generated` check and the
`fix-generated` fixer then keep current; the book's
[Generating a table](book/src/generating-a-table.md) chapter builds one.
`genregions` is not yet among the public API modules, so its signatures
may change.

Test a plugin with `factcheck.testing`, the helpers factcheck's own suite
uses: `Tree` (a unittest case with a temporary directory, not a git
repository, and a `write` helper),
`make_config(root, data)`, and `run_check(name, root, config)`, which
loads the plugins the config lists, runs one check and validates its
result as a real run does. The helpers use only the standard library,
so the test runs under a bare `python3` with factcheck on
`PYTHONPATH`:

```python
import pathlib
from factcheck.testing import Tree, run_check

# tests/ sits beside plugins/ in the consuming repo.
PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins/my-checks.py'

class RosterTest(Tree):
    def test_missing_host_is_found(self):
        self.write('docs/hosts.md', '# Hosts\n')
        found = run_check('my-roster', self.root,
                          {'plugins': {'load': [str(PLUGIN)]}})
        self.assertEqual([item.tag for item in found], ['MY TAG'])
```

The temp tree holds only what the test writes, so the example loads the
plugin by absolute path from its real place in the consuming repo; a
relative path resolves against the temp tree. `run_check` returns each
finding's path as the check built it, relative or absolute; only the
command line rewrites absolute paths relative to the root. `run_check`
lets a check's exceptions reach the test, including the not-a-git-checkout
error a real run reports as skipped. A test that runs git should
call `strip_inherited_git_env()` and `isolate_git_config()` once before
it starts, as factcheck's own suite does: the first stops it reaching the
repo a git hook ran it from, the second stops it reading the developer's
global git config.

## Provenance: parity with check_docs.py

This section records where factcheck came from; using factcheck does
not need it. factcheck is a generalized version of
`check_docs.py`, a checker that <!-- path-ok: the ancestor checker, in another repo -->
lived inside the NixOS repository it checked. That repository switched
to factcheck on 2026-10-30. Before the switch, every check it had was
assigned a new home, so that none would be lost:

| check_docs.py check | home |
|---|---|
| links, anchors, recipes, skills, docrefs, counts, skill-files, rules, summaries, generated, and gen-contents as the fixer `fix-contents` (which lives beside the bundled `contents` check and is always available) | **in factcheck's core** |
| contents, dates, siblings | **bundled plugins** in factcheck, which that repository turns on in its config (in the core until 2026-12-12) |
| lessons (the index half) | **a bundled plugin** in factcheck as `lessons-index`, once it no longer depended on that repository (an example plugin at first, then in the core until 2026-12-12) |
| imports/table (and its static tree reading), secrets, routes, the instances of generated regions | **plugins in that repository** since the switch (its `tools/docchecks/`, loaded by its own `factcheck.toml`). <!-- path-ok: that repo's own file, not ours --> `examples/nixos-plugins/` keeps the versions they started from, as worked examples, and may be behind the live ones |
| lessons (the lessons-map half) | **kept in that repository**: three tools there import one shared module for the map's glob rules, so all three apply the same rules. A copy in factcheck would be a second set of those rules, free to differ from the first |

To verify the switch, factcheck and check_docs.py were both run on a
copy of that repository. They produced identical findings for every
check in the table above except the lessons-map half, both on the
unmodified tree and on a copy with defects added on purpose, and the
generated regions rendered byte-for-byte the same (same marker lines, same tables). The
example plugins contain no facts about that repository's machines in
their code: names, routes and paths in their output come from the
configured sources at run time. The example config does contain that
repository's values; its docs domain is already public.

## Design notes worth keeping

Each of these notes records a decision made after a bug.

- **Scopes never include symlinks.** Symlinked files, such as a
  `README.md` that points at an index page, would otherwise be counted
  twice and could be taken for a page and its sibling. One function
  (`Config.scope`) walks the document tree and makes this decision for
  every scope, and a check that globs a directory itself, such as the
  skills or rules directory, filters the result through
  `config.without_symlinks`, which applies the same rule.
- **There is one definition of a code fence** (`mdcore.fences`,
  following CommonMark's line rules). Every check that needs to know
  whether a line is inside a fence uses it, so no two checks disagree
  about that; the scripts
  factcheck replaced had six definitions.
- **Heading slugs follow GitHub's renderer**, as observed by testing
  the renderer. Punctuation is removed
  without a replacement character, so a heading like
  `` `VMs/_lib/x.nix` `` becomes a slug shaped like `vms_libxnix`. <!-- path-ok: a slug example -->
  Repeated headings get `-1`, `-2` suffixes counted over every heading
  in the document in order, not only the ones a link points at.
- **Each check is added with a test of the case it catches.** A check
  that can detect nothing also passes every run, so the test, in the
  same change, shows that the check reports its case.

## Development

This section is for working on factcheck itself.

```sh
scripts/check                 # the tests, the short-names check, the registry listing, and the self-check
python3 tests/run_parallel.py # the tests alone, one process per test file (TEST_JOBS sets how many at once)
nix develop                   # a shell with Python 3.11, the oldest supported version, plus git, gh and jq
```

Installing factcheck from the nix flake also installs a second command,
`factcheck-test`, which runs factcheck's own test suite against the
installed copy. A repository that uses factcheck as a flake input can
run `factcheck-test` to confirm that the pinned factcheck passes its
tests when built with that repository's nixpkgs.

The short-names check (`scripts/short_names.py check`) fails on a
one-character variable name in a Python file the baseline does not list,
and on a baselined file whose count differs from its baseline (a lower
count means running `short_names.py update`). It also fails on a
one-character name on any line the branch adds or changes against
`origin/experimental`, uncommitted edits included; `--base REF` names another
base. In a clone without the base ref it says it skipped that rule and
checks only the counts. A name that has to stay one character takes a
trailing `# short-name: ok` comment.

CI runs exactly that script on Python 3.11, 3.13 and 3.14. It also
installs the package with `pip install .` and runs the installed
command over this repository, so a subpackage left out of the build
fails in CI; and it checks that a PR's commits carry the standard agent
trailer. A separate workflow builds the book with mdBook and publishes
it from `main`. CI installs no dependencies, because there are none.
`git config core.hooksPath .githooks` enables the local git hooks: they
fix the commit trailer and reject a commit message containing a text
face when you commit, regenerate the wiki's
recent-pages tables when a wiki page is staged, and run `scripts/check`
before a push.

Coding agents working here start at [AGENTS.md](AGENTS.md)
(`CLAUDE.md` is a symlink to it). Human contributors can read it for
the rules the agents follow. The procedures for landing a change, reviewing one, and
writing docs that stay accurate are skills under `.agents/skills/`.
Longer notes, the wiki's style guide and a glossary of terms used in
this repository are in [wiki/00-INDEX.md](wiki/00-INDEX.md); the
[internals](wiki/internals/00-INDEX.md) pages follow a run through the
code and give the steps for adding a check.

## License

MIT -- see [LICENSE](LICENSE).

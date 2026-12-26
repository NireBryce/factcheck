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
`restatement` is enabled; `[lessons] page` and `marker` while `history` or
`lesson-refs` is on. These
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
| [`lessons-index`](#lessons-index) | Checks that a numbered lessons index is complete. | `[lessons] page` (required, no default), `dir` (default: `page` without `.md`), `exempt, fields, marker, articles, check-home`; table shape: `shape, columns, rule-column, home-column, min-overlap`, `[skills] dirs` |
| [`lesson-refs`](#lesson-refs) | Reports a cited lesson number that the lessons index lacks. | `[lessons] page, marker, fields, home-column, shape`, `[lesson-refs] exclude, home-cites, extensions`, `[skills] dirs` |
| [`history`](#history) | Reports lesson numbers that left the lessons index but are still cited. | `[history] enable`, `[lessons] page, marker`, scope `docs` |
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

Checks a lessons index: a page that lists past mistakes, each with a
number that other docs cite and a rule that prevents it from happening
again. A repository can keep the index in one of two shapes. The check is
off until `[lessons] page` names the page.

### One entry per lesson

Each lesson is a list item on the index page and an article in a file of
its own:

```md
# Lessons learned

- **§1** [Back up before a migration](lessons/1-back-up-first.md) — Take a backup before you change the schema. Home: `docs/deploy.md`. Enforced: `scripts/migrate`.
- **§2** [Pin the base image](lessons/2-pin-the-image.md) — Give the image a version, not `latest`. Home: `docs/build.md`. Enforced: not yet.
```

This config checks that page:

```toml
[plugins]
bundled = ["lessons-index"]

[lessons]
page = "docs/lessons.md"
```

`§` comes before each number unless `[lessons] marker` names another
prefix. Each entry must have the fields that `[lessons] fields` lists, each
written as `<field>: `. The default fields are:

- `Home`, the file or skill where a reader finds the rule in full;
- `Enforced`, the test, hook or script that catches the mistake.

The check reports:

- an entry that is not in this form, or that lacks a field;
- an entry whose link is not to its own article, `<number>-<name>.md` in
  the articles' directory (`[lessons] dir`, by default the page's path
  without `.md`);
- an article whose title does not start with `# <number>. `;
- a number from 1 to the highest one used that has no entry or no article,
  and a number used twice.

It tests that a field is there, not what the field says. Files in the
directory that are not lessons go in `[lessons] exempt`.

Two settings change what an entry needs:

- **`articles = "optional"`** lets a short lesson do without an article.
  Its entry then has a title without a link. Add a field that says what
  happened, because no article does:

  ```md
  - **§3** Read the first exit status — Use `set -o pipefail` when you pipe a check. Seen: 2026-01-05, `make test | tail` exited with 0 although a test failed. Home: `docs/deploy.md`. Enforced: none.
  ```

  ```toml
  [lessons]
  page = "docs/lessons.md"
  articles = "optional"
  fields = ["Seen", "Home", "Enforced"]
  ```

- **`check-home = true`** also reads what each Home names. The check then
  reports the same problems with a Home as it does for a table, which the
  next section describes.

The numbers are what other files cite. The [`lesson-refs`](#lesson-refs)
plugin checks those citations.

### One table

Each lesson is a row, and there are no articles:

```md
| Lesson | Rule | Home |
|---|---|---|
| A migration lost a table | Take a backup before you change the schema. | `docs/deploy.md` |
| A release skipped the tests | Run the whole test suite before you tag a release. | skill `ship` |
```

```toml
[plugins]
bundled = ["lessons-index"]

[lessons]
page = "docs/lessons.md"
shape = "table"
```

The check reports a row with no Home, and a Home that names a skill or file
that does not exist. It also reports a REVIEW finding when the files a Home
names use none of the rule's longer words, because the rule may never have
been written there. `[lessons] columns` changes the header the check looks
for, and `rule-column` and `home-column` say which of the columns hold the
rule and its Home.

## `lesson-refs`

Checks the lesson numbers that other files cite. It needs `[lessons] page`
and the shape with [one entry per lesson](#one-entry-per-lesson), because the
rows of a table have no numbers. It reads every file that git tracks, so it
also finds a citation in a script or a config file:

```toml
[plugins]
bundled = ["lessons-index", "lesson-refs"]

[lessons]
page = "docs/lessons.md"
```

The check reports a number that the index has no entry for. It reads these
as citations:

- `§12`, the marker and a number;
- `§§3, 7 and 12` or `§§1-4`, the marker twice and several numbers. For a
  range, it reads the two ends.

It does not read `§4.1`, which is a section of another document. A plain
`§8` that means section 8 of another file is reported only when there is no
lesson 8. End such a line with a comment, `lesson-ok: <reason>`, to leave it
out.

`[lesson-refs]` has these settings:

- **`exclude`** lists globs of files that the check does not read, such as
  `["vendor/**"]`.
- **`home-cites`** turns on a second test: whether the Home of a lesson cites
  the number. A reader of the rule can then find out why it exists. With
  `"skills"`, the check tests each skill that a Home names. With `"all"`, it
  tests each file too.
- **`extensions`** names a directory with a file `<skill>.md` for each skill
  that is a copy from elsewhere. A citation in that file counts for the skill.

## `history`

Reports a doc that cites a lesson after someone removed the lesson from the
index, such as a page that still says "see §2" when the index has no
lesson 2. The check reads the git history of the page that
`[lessons] page` names to find the numbers it once had. Its citation
findings are REVIEW only.

```toml
[plugins]
bundled = ["history"]

[history]
enable = true

[lessons]
page = "docs/lessons.md"
```

The check finds a number on the page in an entry (`**§2**`) or in a heading
that starts with it (`## 2. Pin the base image`). It uses `[lessons] marker`
as the prefix, in entries and in citations. A number that was added back, or
that moved from an entry to a heading in one commit, is not reported. The
check does not read a table, which has no numbers.

A `page` that does not exist is a hard finding, and so is an empty
`marker`.

## `no-faces`

Reports any kaomoji or text face in a git-tracked file: a token of three
or more characters with at least two kaomoji glyphs, a standalone ASCII
face such as `:)` or `^_^`, or the shrug. A line with `no-faces: allow`
is skipped, and emoji are not checked. It is meant for repos whose
agents use kaomoji in chat and must keep them out of committed text.
`faces_in_text`, in the same module, checks one text, such as a commit
message.

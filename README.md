# factcheck

factcheck checks that a project's documentation still matches the
repository it describes.

Documentation goes out of date without any error: when a file is
renamed, deleted, or a config value changes, nothing re-reads the prose
that mentions it. factcheck pulls checkable facts out of markdown files
and compares them with the repository. Examples of such facts are link
targets, `just <recipe>` mentions, page layout conventions, and claims
about a set of things such as "these hosts are enrolled". It compares
them against the filesystem, a justfile, skill directories, or any other
source a plugin knows how to read.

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
  read prose. A hard finding is a strong hint that something is wrong,
  not a proven fact, and a REVIEW finding makes no claim at all; it
  only points at something worth a look.
- **Review what a check enforces before making anything depend on it.**
  The defaults follow the conventions of the repository factcheck came
  from (page headers, paired pages, generated regions). If those are not
  your conventions, a passing run tells you less than it appears to.
  factcheck's first consumer keeps each repository-specific check as a
  plugin in its own repository, where it is reviewed. Doing the same is
  safer than relying on the defaults unexamined.
- **Pin a revision or vendor a copy if you adopt it.** If a CI gate runs
  whatever is currently on `main`, every change to factcheck reaches
  your CI immediately. Decide whether you want that.

The extraction was checked for parity: on its source repository,
factcheck and the checker it replaced produced identical findings. The
cautions above are about what a parity run cannot show, namely how well
the checks fit your repository and how stable the API will be.

## Quickstart

On a machine without nix, install it like any other Python tool. Since
it has no dependencies, this is the only step:

```sh
pipx install git+https://github.com/NireBryce/factcheck
# or: pip install --user git+https://github.com/NireBryce/factcheck
```

Common commands:

```sh
./bin/factcheck check              # every registered check, against the current directory
./bin/factcheck links --root .    # one check
./bin/factcheck checks            # list what's registered
./bin/factcheck links --help          # one command's usage and what it does
./bin/factcheck fix-contents PAGE.md   # a fixer, which edits files instead of reporting
./bin/factcheck fix-generated PAGE.md  # rewrite generated regions from their sources
./bin/factcheck fix-refs dry-run        # after `git mv`: list the references it would rewrite
```

Without a config file, the `docs` and `pages` scopes (the sets of files
the checks read) include every markdown file under the root that is not
a symlink, excluding `.git`. Most real repositories need explicit
scopes:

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
load = ["plugins/my-checks.py"]
```

The config file is `<root>/.agents/factcheck`, written in TOML. TOML
can be edited by hand, allows comments, and is the only config format
Python's standard library can read (#21). The older location,
`factcheck.toml` at the repository root, is still read when the new <!-- path-ok: the legacy name, the sentence is about it -->
location has no file, so a repository can update its pinned factcheck
and move its config separately. Scope patterns and excludes use the
same glob syntax as rule files: `**/` matches any number of directories,
`*` and `?` match within one path segment, `{a,b}` matches either
alternative, and square brackets are matched literally.

Plugins are turned on and off only in this file. A plugin module runs
only when `[plugins] load` lists it, so removing it from the list turns
it off; there is no separate flag.

## The checks

The table rows are generated from the check registry, so a check
registered without a description fails factcheck's self-check until it
has one. The last two columns are written by hand.
`factcheck fix-generated README.md` regenerates the table, using
`plugins/readme_checks_table.py`. Checks that this repository adds
through its own plugins, such as the wiki's `concepts` check, are not
part of the tool and have no row.

<!-- generated:checks-table -- from the check and fixer registries, by factcheck; change the source, not this table. Hand-written, kept per row: claims it checks, bindings (config) -->

| check | claims it checks | bindings (config) |
|---|---|---|
| `conflicts` | a merge left its conflict markers in a doc: a `<<<<<<<` or `>>>>>>>` line, and a bare `=======` or diff3 base marker between them (alone `=======` is a heading underline). Hard in prose, REVIEW inside fenced code; a fence that shows a conflict on purpose takes `<!-- conflict-ok: reason -->` on the line before it | scope `docs` |
| `recipes` | every backtick `` `just <recipe>` `` mention names a real recipe (handles `just key=value <recipe>` overrides, `mod` module names, and just's flags and their values) | scope `docs`, `[recipes] justfile` |
| `commands` | a program's own subcommand mentions name a real path in its command tree: each backtick span starting with the configured program name, and the first backticked cell of each table row under a configured heading, walked down a tree read from a static source (never by running the program). A word that is no subcommand where it stands is a hard finding; one that exists under another parent is a REVIEW naming where. A tree source that yields nothing is itself a finding. Opt-in; a line with `<!-- command-ok: reason -->` is skipped | `[commands] prog` (required), `tree` (`{ file, pattern }` or `{ plugin }` registered with `register_tree`), `table-headings` |
| `skills` | every "skill X" / "X skill" mention names a real skill directory | scope `docs`, `[skills] dirs` |
| `skill-files` | the skill files themselves: the four lookups re-applied to skill prose (backticked-anywhere, bare-in-fences `just` mentions; skill mentions; relative links; repo-rooted backtick paths), plus SKILL.md-only rules — frontmatter `name` matching its directory, a one-sentence description with no repo paths, `when_to_use` under the harness listing cap, plain-YAML-safe values, unknown frontmatter keys, the `**Needs:**` tag vocabulary, and a ban on ` ```! ` / `!`backtick`` ` injection syntax | `[skills] dirs`, `[recipes] justfile`, `[skill-files]` keys/caps/prefixes/needs |
| `links` | every relative markdown link resolves to a real file (percent-decoded first) | scope `docs` |
| `anchors` | every `#fragment` resolves to a real heading, slugged the way GitHub renders it, including `-1` dedup counters | scope `docs` |
| `paths` | backticked filenames in the docs that name no git-tracked file, matched by suffix (`checks/links.py` finds `factcheck/checks/links.py`) after dropping `./`/`../`. REVIEW only: historical names kept to explain a rename are a legitimate reason a mention won't resolve. Opt-in; a line with `<!-- path-ok: reason -->` is skipped | scope `docs`, `[paths] enable, exts, ignore` |
| `symbol-refs` | a name given beside a backticked path, `` `factcheck/checks/paths.py` (`resolves`, `normalize`) ``, occurs in that file as a whole word (dotted names check each part). A hard finding when the file resolves and lacks the name; a missing or untracked file is left to `paths`; a parenthesis that is not a plain name list is prose and skipped. Opt-in; a line with `<!-- symbol-ok: reason -->` is skipped | scope `docs`, `[symbol-refs] enable` |
| `contents` | a page's `## Contents` list matches its own headings; a page that should have one has one | scope `pages`, `[contents] exempt` |
| `pins` | every configured `[[pins]]` entry resolves to exactly one region of its file today — by 1-based `line`, by a `start`/`end` pair of literal per-line patterns, or by `heading` (+`level`) — and any `contains` text still sits inside the region; a selector matching more than one line resolves to nothing rather than to the first hit | config `[[pins]]` tables: `id`, `file`, one of `line` / `start`+`end` / `heading`, optional `level`, `contains`; tools `pin-gen`, `pin-show` |
| `dates` | the `_Last modified: YYYY-MM-DD_` line exists right after the title, in exactly the configured shape, names a real date, and isn't in the future | scope `pages`, `[dates] line, exempt` |
| `counts` | prose count claims — "all five hosts", "all three nixos hosts", "two of the three nixos hosts" — against actual counts | scope `docs`, `[counts] noun, classes, source, counters`, counters from plugins |
| `generated` | every registered generated region exists on its home page and renders exactly what its source produces today; hand-written columns are carried per row, and a new row's empty hand cell is a finding until filled | regions registered by plugins |
| `siblings` | the `<page>-for-agents.md` pairing: no orphans, long sources have a sibling (or a folded `## Quick facts` section), the sibling isn't older than its source unless a dated reviewed-line says why, word budget (REVIEW only), back-links both ways | scope `pages`, `[siblings] suffix, required-words, budget, fold-heading, exempt` |
| `lessons-index` | a numbered lessons index stays whole: one `- **§N**` entry per lesson, linking its own `N-slug.md` article and stating the rule, each carrying the required fields (default `Home:` and `Enforced:`), an article for every number, no gaps from 1 to the top. Opt-in: off until `page` is set <!-- path-ok: example names -->. With `shape = "table"` the page is instead one table (default header Lesson, Rule, Home): every row has a Home, every skill and path the Home names resolves (hard), and a Home whose files share none of the rule's distinctive terms is a REVIEW | `[lessons] page, dir, exempt` (no default), `fields, marker`; table shape: `shape, columns, rule-column, home-column, min-overlap` |
| `drift` | where an accuracy pass should start: each doc's commits since its date (the `dates` line, else its last commit) under the files and directories it cites in backticks or links, markdown changes not counted. REVIEW only, top docs first; a commit under a cited path is a lead, not a claim the doc is wrong. Opt-in | scope `docs`, `[dates] line`, `[drift] enable, top, min-commits, min-dir-depth` |
| `rules` | path-scoped rule files: frontmatter is exactly a non-empty `paths:` list of quoted globs, every glob matches a git-tracked file, and the pointer doc names each rule | `[rules] dir, pointer` |
| `summaries` | every tracked file under a directory carries a marker line (default: `# package summary:` on package modules) | `[summaries] dir, suffix, marker, tag, exclude-*` |
| `docrefs` | cross-references the narrower checks miss: `just <module> <helper>` naming no recipe in that just module; a `<skills-dir>/<name>` path or an unquoted hyphenated skill mention naming no skill directory; backticked paths under directories that moved (a config data table); a sentence naming one markdown page plus a quoted "…section" the page doesn't have; and BARE COUNT — a number from three up directly before a countable noun, unless the sentence names that many items, ends in a colon, carries a date or "as of", or opts out with `<!-- count-ok: reason -->` | scope `docs` + skills, `[docrefs] agent-module, moved-dirs, count-nouns, exempt` |
| `issue-refs` | a closed issue cited in a sentence that still reads as pending (`tracked in`, `see issue`, `until`, `planned`, `TODO`, `the ... work`): `issue N`, `#N` and issue URLs into the same repo are looked up with `gh`, cached per run, and reported as REVIEW only; `all = true` reports every closed reference. A reference whose preceding word names another project (a hyphen, dot or slash in it, or listed in `foreign`) is skipped. Needs the `gh` capability, so it prints a skip line without it; a lookup `gh` fails is reported once. Opt-in; a line with `<!-- issue-ok: reason -->` is skipped | `[issue-refs] enable, repo, all, foreign` |
| `restatement` | prose stated twice: word 8-grams shared between any two docs, merged into spans, a pair reported once they add up to `min-words`. Fences, H1 lines and Contents blocks don't count; `<page>` / `<page>-for-agents` sibling pairs are held back as by-design. REVIEW only, most-overlapping first. Opt-in | scope `docs`, `[siblings] suffix`, `[restatement] enable, min-words, top, siblings, exempt-pairs` |
| `history` | lesson numbers that left the lessons index but are still cited elsewhere: git history shows the number leaving the `**§N**` / `## N.` shapes on the page, and today's docs still say §N. REVIEW only; a number re-added, or changed shape in one commit, never counts. Opt-in and vacuous without the lessons page <!-- path-ok: example shapes --> | `[history] enable`, `[lessons] page`, scope `docs` |
| `fix-contents` | *fixer*: rewrites a Contents block in place; replaces only the bullet run, never the surrounding prose | — |
| `fix-generated` | *fixer*: rewrites every registered region on the named pages from its source, keeping hand-written cells per row; prints any hand text a dropped row carried, and exits 1 while a hand cell is empty | regions registered by plugins |
| `fix-refs` | *fixer*: after `git mv`, rewrites references to the moved paths in every tracked text file -- markdown links (re-relativised from the linking file's new location), reference definitions, and bare repo paths in prose, code and scripts; whole-directory moves are inferred. Paths a program builds from pieces, and depth-sensitive code in moved scripts, print as `REVIEW` lines instead. `factcheck fix-refs dry-run` lists what would change | `[fix-refs] exclude`; extra moves as `OLD=NEW` arguments |

<!-- /generated -->

The `counts` check gets its counters from three places, in order of
precedence: a fixed value in config (`total = 5`), a glob count
(`total = { glob = "units/*.md" }`), or a function a plugin registers.
`examples/nixos-plugins/roster.py` is an example of the last kind: it
reads a hosts file directly, without evaluating any Nix. A repository
with no counters configured passes trivially, because there is nothing
to compare. A partly configured set of counters is reported as a
finding, so a missing counter is not silently skipped.

Every convention a check relies on is configurable. The defaults are the
conventions of the repository factcheck was extracted from, and each one
can be overridden.

## Findings

Each finding prints as one line: `TAG  path: message`. A finding from a
heuristic that cannot be sure is tagged `REVIEW` and never fails a run
by itself; the output says when REVIEW findings were present, so they
are not missed. Every other finding is a hard finding and makes the run
exit with status 1.

Exit status 2 means factcheck could not run properly. The causes are a
usage error (an unknown flag or command, or a root that is not a
directory), a check that reads git-tracked files being run outside a git
checkout, or a plugin check returning something other than `Finding`
objects. The message says which of these happened and names the check;
it never prints a traceback. After the findings, factcheck prints one
`-> TAG: see <advice>` line for each kind of finding, pointing at how to
fix it.

`--skip=a,b` leaves the named checks out of `check` and says so in the
output. A `--skip` name that matches no check is an error, so a typo
cannot silently skip nothing. A check can also declare capabilities it
needs (`needs=("nix",)`). Where a capability is missing, the check is
skipped and the output says so.

## Pins

Tests and tools outside the docs sometimes need to refer to a specific
region of a document. Referring to it by line numbers breaks on any
edit. A pin identifies the region by its structure instead, with one
`[[pins]]` entry per region in the config file:

```toml
[[pins]]
id = "install-steps"
file = "README.md"
start = "## Install"
end = "## Uninstall"
contains = "pipx install"   # optional: this text must be inside the region
```

`heading` (with an optional `level`) selects a section the same way a
markdown renderer nests headings; a heading inside a fenced code block
is never matched. The `pins` check reports a hard finding when a pin no
longer resolves, when it matches more than one place, or when its
`contains` text is gone. That way a reference that would otherwise point
at the wrong text fails visibly. You can generate pins from the current
file (`--write` adds them to the config) and show where existing pins
resolve:

```sh
./bin/factcheck pin-gen README.md --id install-steps --heading Install
./bin/factcheck pin-show              # prints "id file:lo-hi", one line per pin
```

## Plugins

A plugin is a Python module that registers checks when it is imported.
List it in the config by its path relative to the repository root:

```toml
[plugins]
load = ["plugins/my-checks.py"]
```

```python
# plugins/my-checks.py -- a complete minimal plugin
from factcheck.findings import Finding
from factcheck.registry import check

@check('my-roster', needs=())          # needs=("nix",) if it runs nix
def check_my_roster(root, cfg):
    ...
    return [Finding('MY TAG', rel_path, "what's wrong")]
```

A check must return an iterable of `Finding` objects, which is empty
when there is nothing to report. Returning a plain string, or `None`
because of a forgotten `return`, stops the run with exit status 2 and a
message naming the check. If a helper cannot import factcheck (for
example, a hook module that must use only the standard library), have
it return its own tuples or strings, and convert them to `Finding`
objects in the plugin.

Registering a check is all that is needed to wire it up. A registered
check gets its own subcommand, a place in the output order of `check`,
and `--skip` support; no other code needs to know its name. Loading a
plugin module a second time replaces its checks rather than registering
them twice, so a caller can re-run the tool in the same process.
`plugins/example/pending-decisions.py` is the smallest real example.
Fixers register through `factcheck.fixers` and are never run by
`check`: fixers rewrite files, while checks only report.

## Provenance: parity with check_docs.py

factcheck is a generalized version of `check_docs.py`, a checker that <!-- path-ok: the ancestor checker, in another repo -->
lived inside the NixOS repository it checked. That repository switched
to factcheck on 2026-10-30. Before the switch, every check it had was
assigned a new home, so that none would be lost:

| check_docs.py check | home |
|---|---|
| links, anchors, contents + gen-contents, dates, siblings, recipes, skills, docrefs, counts, skill-files, rules, summaries, generated | **in factcheck's core** |
| lessons (the index half) | **in factcheck's core** as `lessons-index`, once it no longer depended on that repository (it was an example plugin before) |
| imports/table (and its static tree reading), secrets, routes, the instances of generated regions | **plugins in that repository** since the switch (its `tools/docchecks/`, loaded by its own `factcheck.toml`). <!-- path-ok: that repo's own file, not ours --> `examples/nixos-plugins/` keeps the versions they started from, as worked examples, and may be behind the live ones |
| lessons (the lessons-map half) | **kept in that repository on purpose**: three tools there import a single shared module for the map's glob rules, so that they cannot disagree. A copy here would be the kind of duplicate that arrangement exists to prevent |

Verification: on a copy of that repository, factcheck and check_docs.py
produced identical findings for every check compared, which is all
fifteen except the lessons-map half. This held both on the unmodified
tree and with defects deliberately added, and the generated regions
rendered byte-for-byte the same (same marker lines, same tables). The
example plugins contain no facts about that repository's machines in
their code: names, routes and paths in their output come from the
configured sources at run time. The example config does contain that
repository's values; its docs domain is already public.

## Design notes worth keeping

Each of these notes records a decision made after a bug.

- **Symlinks are never scanned.** Symlinked files, such as a `README.md`
  that points at an index page, would otherwise be counted twice and
  could look like page pairs nobody wrote. One function walks the
  document tree and makes this decision, so a new check cannot bring the
  problem back by globbing on its own.
- **There is one definition of a code fence** (`mdcore.fences`,
  following CommonMark's line rules). The scripts factcheck replaced had
  six different ideas of what a fence is; one was defined twice in the
  same file, and the second definition silently replaced the first.
- **Heading slugs follow GitHub's actual behaviour**, worked out by
  testing the renderer rather than assumed. Punctuation is removed
  without a replacement character, so a heading like
  `` `VMs/_lib/x.nix` `` becomes a slug shaped like `vms_libxnix`. <!-- path-ok: a slug example -->
  Repeated headings get `-1`, `-2` suffixes counted over every heading
  in the document in order, not only the ones a link points at.
- **A passing run does not show that a check works.** Every check is
  added together with a fixture test of the case it exists to catch, in
  the same change.

## Development

```sh
scripts/check   # the tests, the short-names check, the registry listing, and the self-check
```

CI runs exactly that script on Python 3.11, 3.13 and 3.14, and also
checks that a PR's commits carry the standard agent trailer. There are
no dependencies and nothing to install.
`git config core.hooksPath .githooks` enables the local git hooks: they
fix the commit trailer when you commit, regenerate the wiki's
recent-pages tables when a wiki page is staged, and run `scripts/check`
before a push.

Coding agents working here should start at [AGENTS.md](AGENTS.md)
(`CLAUDE.md` is a symlink to it), which human contributors may find
useful too. The procedures for landing a change, reviewing one, and
writing docs that stay accurate are skills under `.agents/skills/`.
Longer notes, the wiki's style guide and a glossary of terms used in
this repository are in [wiki/00-INDEX.md](wiki/00-INDEX.md).

## License

MIT -- see [LICENSE](LICENSE).

# factcheck

Checks the claims a project's documentation makes against the repository
it documents.

Docs drift silently: nothing about a rename, a deleted file, or a changed
config reads the prose that describes it. factcheck extracts structured,
checkable facts from markdown -- link targets, `just <recipe>` mentions,
page conventions, set-claims like "these hosts are enrolled" -- and
compares them against reality: the filesystem, a justfile, skill
directories, or any source a plugin knows how to read.

It runs on the Python standard library alone (3.11+), from a checkout,
with no install step, so it can live in pre-commit hooks, CI, and
degraded environments that have no package manager. Extracted from a
working doc-vs-repo checker in a large NixOS configuration repo, where
every design choice below was paid for at least once.

## Status: experimental -- review findings, and review the checks, before trusting either

This tool is young (extracted 2026-10-30) and its API -- config keys,
the plugin registry, finding formats -- will still move. Three things
follow from that:

- **Read a finding before acting on it.** The checks are heuristics over
  prose; a hard finding is a claim worth checking, not a verified fact,
  and the REVIEW findings are explicitly not assertions at all.
- **Review what a check enforces before gating anything on it.** The
  defaults encode the conventions of the repo it was extracted from
  (page headers, sibling pairs, generated regions); they may not be your
  conventions, and "the run is green" then means less than it looks.
  Its first consumer keeps every repo-specific checker as an in-repo
  plugin, reviewed there -- copy that discipline rather than trusting
  the defaults blind.
- **Pin or vendor if you adopt it.** A moving `main` behind a gate is a
  supply-chain decision to make deliberately, not inherit.

The extraction was parity-verified: on its source repo, factcheck and
the checker it replaced produced identical findings. The warning above
is about the parts no parity run can prove -- fit to your repo, and the
API's stability.

## Quickstart

On a machine without nix, install it like any Python tool (it is
stdlib-only, so the install is the only step):

```sh
pipx install git+https://github.com/NireBryce/factcheck
# or: pip install --user git+https://github.com/NireBryce/factcheck
```

```sh
./bin/factcheck check              # every registered check, against cwd
./bin/factcheck links --root .    # one check
./bin/factcheck checks            # what's registered
./bin/factcheck links --help          # one command's usage and what it does
./bin/factcheck fix-contents PAGE.md   # a fixer, not a check
./bin/factcheck fix-generated PAGE.md  # rewrite generated regions from their sources
./bin/factcheck fix-refs dry-run        # after `git mv`: what references it would rewrite
```

With no config file, the `docs` and `pages` scopes are every
non-symlink markdown file under the root (never under `.git`). Most real
repos want explicit scopes:

```toml
# .agents/factcheck
[scopes]
docs = ["docs/**/*.md", "README.md", "CONTRIBUTING.md"]
pages = ["docs/**/*.md"]
# drop paths from every scope; `<scope>-exclude` drops them from one:
exclude = ["**/generated/**"]

[recipes]
justfile = "Justfile"

[checks]
# a check switched off is a decision, recorded here; a name nothing
# answers to is an error, like --skip
disabled = []

[plugins]
load = ["plugins/my-checks.py"]
```

The config file is `<root>/.agents/factcheck`, in TOML — hand-editable,
commentable, and the only config language a stdlib-only tool can offer
(#21). The root-level `factcheck.toml` the tool originally used is still <!-- path-ok: the legacy name, the sentence is about it -->
read when the new location has no file, so pinned checkouts and their
configs migrate independently. Scope patterns and excludes match with
the same glob language rule files use: `**/` spans directories, `*` and
`?` stay in one segment, `{a,b}` alternates, brackets are literal.

Plugins are enabled and disabled entirely from this file: a module only
runs when `[plugins] load` lists it, so a plugin you stop listing is
switched off — no separate flag.

## The checks

The rows below are generated from the registry, so a check that registers
without a description fails the self-check until it has one; the two prose
columns are hand-written. `factcheck fix-generated README.md` regenerates
it (`plugins/readme_checks_table.py`).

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
| `dates` | the `_Last modified: YYYY-MM-DD_` line exists right after the title, in exactly the configured shape, names a real date, and isn't in the future | scope `pages`, `[dates] line` |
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

Counters for `counts` come from three places, in precedence order: a
static value in config (`total = 5`), a glob count (`total = { glob =
"units/*.md" }`), or a plugin-registered function — see
`examples/nixos-plugins/roster.py`, which reads a hosts file statically,
no evaluation needed. A repo with no counters at all gets a vacuous
pass; a *partially* configured set is a finding, not a silent gap.

Conventions vary; bindings are config. The defaults are the conventions
factcheck was extracted from -- every one overridable, none load-bearing.

## Findings

A finding prints as one line, `TAG  path: message`. Findings a heuristic
can't be sure about are marked `REVIEW` and never fail a run on their own
(the run says so explicitly rather than passing silently); everything else
is hard and exits 1. Exit 2 means a usage error (an unknown flag or
command, a root that isn't a directory), or a check that reads git-tracked
files could not run because the root isn't inside a git checkout, or a plugin
check returned something other than `Finding` objects; it says which and
names the check, never with a traceback. After the findings, one
`-> TAG: see <advice>` line per kind points at the fix.

`--skip=a,b` leaves named checks out of `check` and says so in the output;
a `--skip` name that matches no check is an error, not a no-op. Checks can
also declare capability needs (`needs=("nix",)`) and are skipped, loudly,
where the capability is missing.

## Pins

External tests and tooling that cite a region of prose shouldn't pin line
numbers: any edit invalidates them. A pin names the region by structure
instead — one `[[pins]]` entry per region in the config file:

```toml
[[pins]]
id = "install-steps"
file = "README.md"
start = "## Install"
end = "## Uninstall"
contains = "pipx install"   # optional tripwire: must sit inside the region
```

`heading` (+ optional `level`) selects a section the way the renderer
nests it; a heading inside a fenced code block is never one. The `pins`
check makes a pin that no longer resolves, matches more than one line, or
whose `contains` text vanished a hard finding, so a reference that would
silently point somewhere else fails loudly instead. Generate pins from
today's file (`--write` appends to the config) and read their current
resolutions:

```sh
./bin/factcheck pin-gen README.md --id install-steps --heading Install
./bin/factcheck pin-show              # id file:lo-hi, one line per pin
```

## Plugins

A plugin is any Python module that registers checks at import time. List
it in the config by repo-relative path:

```toml
[plugins]
load = ["plugins/my-checks.py"]
```

```python
# plugins/my-checks.py -- the whole seam
from factcheck.findings import Finding
from factcheck.registry import check

@check('my-roster', needs=())          # needs=("nix",) if it shells out
def check_my_roster(root, cfg):
    ...
    return [Finding('MY TAG', rel_path, "what's wrong")]
```

A check must return an iterable of `Finding` objects, an empty one when
clean. A plain string, or `None` from a forgotten `return`, stops the run
with exit 2 and a message naming the check. A helper that cannot import
factcheck (a stdlib-only hook module, say) should return its own tuples or
strings, and the plugin wraps them in `Finding` at the boundary.

Registration is the subcommand table: a registered check gets its own
subcommand, a place in `check`'s output order, and `--skip` support, and
nothing else has to know its name. Re-executing a plugin module replaces
its checks instead of duplicating them, so callers can exec the tool afresh
per invocation. See `plugins/example/pending-decisions.py` for the smallest
real one. A fixer registers through `factcheck.fixers` and never joins
`check`'s aggregate -- fixers rewrite files; checks only report.

Test a plugin with `factcheck.testing`, the helpers factcheck's own suite
uses: `Tree` (a unittest case with a temp repo and a `write` helper),
`make_config(root, data)`, and `run_check(name, root, config)`, which
loads the plugins the config lists, runs one check and validates its
result as a real run does. Stdlib only, so the test runs under a bare
`python3` with factcheck on `PYTHONPATH`:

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
        self.assertEqual([f.tag for f in found], ['MY TAG'])
```

The temp tree holds only what the test writes, so the example loads the
plugin by absolute path from its real place in the consuming repo; a
relative path resolves against the temp tree. `run_check` lets a
check's exceptions reach the test, including the not-a-git-checkout
error a real run reports as skipped. A test that runs git should
call `strip_inherited_git_env()` once before it starts, as factcheck's own
suite does.

## Provenance: parity with check_docs.py

factcheck generalizes a checker (`check_docs.py`) that lived inside the <!-- path-ok: the ancestor checker, in another repo -->
NixOS repo it checked. That repo adopted this tool on 2026-10-30, and
every check it had was given a declared home, so none could silently
disappear at the switch:

| check_docs.py check | home |
|---|---|
| links, anchors, contents + gen-contents, dates, siblings, recipes, skills, docrefs, counts, skill-files, rules, summaries, generated | **factcheck core now** |
| lessons (index half) | **factcheck core** as `lessons-index`, since it stopped being repo-specific (an example plugin until then) |
| imports/table (+ the static tree reading), secrets, routes, generated region instances | **plugins in that repo** (its `tools/docchecks/`, wired by its own `factcheck.toml` <!-- path-ok: that repo's own file, not ours -->) since the switch; `examples/nixos-plugins/` keeps the copies they started from, as worked examples, and may lag the live ones |
| lessons (the lessons-map half) | **stays repo-carried, deliberately**: the map's glob semantics is a single shared module three readers there import so they cannot disagree; an example copy here would be exactly the duplicate the contract exists to prevent |

Verified: on a copy of that repo, factcheck and check_docs.py produce
identical finding sets for every check compared -- all fifteen except
the lessons-map half, on an untouched tree and with defects injected,
including the generated regions rendering byte-identically (same marker
lines, same tables). The example plugins carry no fleet facts in code:
names, routes and paths in their output come from the configured
sources at runtime; the example config holds this fleet's values, whose
docs domain is already public on its own site.

## Design notes worth keeping

- **Symlinks are never scanned.** README-style symlinks double word counts
  and invent sibling pairs nobody wrote; the walker is the one place that
  decides, so a new check can't reintroduce it by globbing directly.
- **Fences have one definition** (`mdcore.fences`, CommonMark line rules).
  The ancestor's scripts once carried six ideas of what a fence is; one
  was defined twice in one file and the later one silently won.
- **Slugs are GitHub's, reverse-engineered**, not assumed: punctuation
  disappears with nothing in its place (`` `VMs/_lib/x.nix` `` slugs to <!-- path-ok: a slug example -->
  `vms_libxnix`-shaped strings), and repeated headings get `-1` counters
  fed by every heading in document order, not just the ones you want.
- **A clean run proves nothing.** Every check lands with a fixture test
  against the case it exists to catch, in the same change.

## Development

```sh
scripts/check   # the tests, the registry listing, and the self-check
```

CI runs exactly that script on Python 3.11, 3.13 and 3.14, plus a check
that a PR's commits carry the canonical agent trailer. No dependencies;
no install. `git config core.hooksPath .githooks` wires the local hooks
(trailer fix-up at commit, `scripts/check` before push).

Agents working here start at [AGENTS.md](AGENTS.md) (`CLAUDE.md` is a
symlink to it); the procedures for landing a change, reviewing one, and
writing docs that stay true are skills under `.agents/skills/`.

## License

MIT -- see [LICENSE](LICENSE).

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

This README is an overview. [The book](book/src/introduction.md) is the
manual: a walk-through that builds a small repository and runs factcheck
on it, then a reference for every command, check and config key. Longer
guides, such as rolling factcheck out on an existing repository, are in
[the wiki](wiki/00-INDEX.md).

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
manager.

factcheck works on a repository in any language. Some defaults come from
the repository factcheck was extracted from, and the config can change
each of them.

## Status: experimental -- review findings, and review the checks, before trusting either

factcheck is young (extracted on 2026-10-30 from a larger repository's
[documentation checker](wiki/internals/design-notes.md#provenance-parity-with-check_docspy)),
and its config keys, plugin registry and finding format may all change.
In practice this means:

- **Read a finding before acting on it.** The checks are heuristics that
  read prose. A hard finding (one that fails the run) usually means
  something is wrong, but the check can be mistaken. A REVIEW finding
  does not fail the run by itself; it marks a line for a person to read and decide
  about.
- **Check that each check's settings fit your repository before making
  anything depend on it.** The defaults come from the repository
  factcheck was extracted from. A check whose defaults don't match your
  layout may find nothing to compare, and then passes without checking
  anything. Read a check's section in
  [The checks](book/src/checks.md) and set its settings. A check
  that only makes sense for your repository belongs in a
  [plugin](book/src/plugin-api.md) kept there.
- **Install a fixed commit, or keep a copy in your repository.** If your
  CI installs whatever is on factcheck's `main` branch, every change to
  factcheck reaches your CI as soon as it is merged there.

## Quickstart

Install factcheck and run it at the top of a repository:

```sh
pipx install git+https://github.com/NireBryce/factcheck@main
factcheck check
```

If you use Nix, `nix run github:NireBryce/factcheck/main -- check` runs
it without installing. Keep `main` in the URL: it holds the promoted,
known-good versions, and without it you get `experimental`, the default
branch, where new work lands first.

Without a config file, `check` reads every markdown file under the
current directory. Choose the files, and turn on the checks that are off
by default, in `.agents/factcheck`:

```toml
[scopes]
docs = ["docs/**/*.md", "README.md"]   # the files whose claims are checked
exclude = ["**/generated/**"]

[paths]
enable = true
```

`factcheck checks` lists every check, and `factcheck <check> --help`
describes one. [Setting up factcheck](book/src/setting-up.md) covers the
other commands, the whole config file, git hooks and GitHub Actions.

## Easy to miss

A run that prints `no findings` and exits 0 may have checked less than you
expect. This applies to coding agents as much as to people. After turning
a check on, add one error it should report to a real page, run it, and
confirm that it reports the error.

**These checks are off until your config turns them on.** `factcheck
check` does not say that they are off. Running one by name while it is off,
such as `factcheck paths`, prints `no findings` and exits 0.

| check | what it reports | what turns it on |
|---|---|---|
| [`paths`](book/src/checks.md#paths) | a backticked file name that git does not track | `[paths] enable = true` |
| [`symbol-refs`](book/src/checks.md#symbol-refs) | a function or setting named beside a file that no longer contains it | `[symbol-refs] enable = true` |
| [`restatement`](book/src/checks.md#restatement) | the same prose or code in two docs | `[restatement] enable = true` |
| `restatement`, [paraphrase comparison](wiki/guides/finding-retold-passages.md) | two sections that use mostly the same words in different sentences | `[restatement] paraphrase = true` as well as `enable` |
| [`drift`](book/src/checks.md#drift) | the docs whose cited files changed most since the doc did | `[drift] enable = true` |
| [`issue-refs`](book/src/checks.md#issue-refs) | a closed issue that a doc still describes as pending | `[issue-refs] enable = true`, and the `gh` program |
| [`counts`](book/src/checks.md#counts) | a count such as "all five hosts" that is wrong | a counter under `[counts.counters]` or from a plugin; `[counts] noun` if you count something other than hosts |
| [`commands`](book/src/checks.md#commands) | a subcommand your program does not have | `[commands] prog` and `tree` |
| [`review-age`](book/src/checks.md#review-age) | a dated review line that is too old | `[review-age] pattern` |

The paraphrase comparison matches words, not meaning. It misses the same
facts told in other words and sections with fewer than 15 distinct words,
and it may report nothing in a very small set of docs.

`portals`, `mirrors`, `pins` and `caps` check nothing until you configure
them. Markers alone are not enough: `portals` also needs
`[portals] dir`. `skill-files` and `rules` check nothing when your skills
and rules are not in `.agents/skills` and `.agents/rules`, unless
`[skills] dirs` and `[rules] dir` name the folders. `summaries` works on
any kind of file: set `[summaries] dir` to the folder, `suffix` to the
file ending and `marker` to a regex for the line each file must have.

[Bundled plugins](book/src/bundled-plugins.md), such as `dates` and
`contents`, are off until `[plugins] bundled` names them. Running one by
name while it is off exits with status 2. `lessons-index`, `lesson-refs` and
`history` report nothing until `[lessons] page` names the page, and `history`
also needs `[history] enable = true`.

**These runs pass although something needs attention:**

- **REVIEW findings exit 0.** A hook or CI job passes with them, so
  somebody has to read the output. Apart from config errors, `paths`,
  `restatement`, `drift`, `issue-refs` and `history` report only REVIEW
  findings, and so does `review-age` for an overdue line.
- **A misspelled config key is a REVIEW finding.** `[paths] enabel = true`
  leaves `paths` off, and the run still passes.
- **A scope pattern that matches no file gives no finding.** With
  `docs = ["doc/**/*.md"]` and a folder named `docs/`, no doc is checked.
- **factcheck does not search upward for the repository.** Run from a
  subfolder, it ignores your config and reads only the files below that
  folder. Run it at the top, or pass `--root`.
- **`restatement` and `drift` stop at `top` findings** and do not say that
  they left any out. The default is 15 for each comparison in
  `restatement`, and 10 for `drift`.
- **`issue-refs` is skipped when `gh` is not installed.** The run prints a
  line that says so, and passes.

**These things are never checked:**

- web links: factcheck does not request a URL;
- links inside code, except in skill files;
- reference links (`[text][ref]`) and HTML `href` and `src` attributes;
- names that `paths` does not take for a file: it reads names ending in
  `.nix`, `.py`, `.sh`, `.md`, `.yaml`, `.yml`, `.json` or `.toml`, and
  `[paths] exts` replaces that list;
- names without backticks: `recipes` checks `` `just build` `` but not
  "run just build".

**These cause confusing results:**

- `paths` compares names with the files git tracks, so it reports a new
  file until you `git add` it.
- `fix-refs` reads moves that `git mv` staged, so run it before you commit
  the move. Afterwards, `fix-refs apply OLD=NEW` rewrites paths written
  from the repository root, but not a relative link such as `[x](x.md)`.
- `check` never runs a fixer. After you edit a library file, a mirror's source or
  the source of a generated table, run the fixer yourself.
- Without a config, factcheck reads every markdown file under the root,
  including `node_modules` and files git ignores. Use `[scopes] exclude`.
- `drift` needs the full git history. In GitHub Actions, set
  `fetch-depth: 0` on the checkout step.

## Where the rest is

### Using factcheck in a repository

[Setting up factcheck](book/src/setting-up.md) covers installing,
commands, scopes, the config file, pinning a commit, git hooks and CI.

### The checks

[The checks](book/src/checks.md) lists every check and fixer, what it
checks and the settings it reads, with a section on each.

### Bundled plugins

[Bundled plugins](book/src/bundled-plugins.md) lists the checks that
enforce one way of keeping docs, such as a date line on every page. They
are off until your config names them.

### Findings

[Findings and exit statuses](book/src/findings.md) explains the output,
what makes a run fail, and how to leave a check out.

### Text portals and mirrors

[Text portals, mirrors and pins](book/src/blocks-mirrors-pins.md) describes how
to keep text that appears in several files the same. The
[text portal specification](https://github.com/NireBryce/text-portal/blob/main/SPEC.md) defines the
markers for other programs that read or write them.

### Pins

[Pins](book/src/blocks-mirrors-pins.md#pins) name a region of a document,
so a test or script can refer to it without line numbers.

### Plugins

[Plugin API](book/src/plugin-api.md) is the reference for writing a check
of your own, and [Writing a plugin](wiki/guides/writing-a-plugin.md) is
the step-by-step guide.

## Development

**Warning: a coding agent uses many tokens in this repository.** Its
`AGENTS.md` is about ten times as long as is usual, and an agent reads it in
every session, together with the descriptions of the skills in
`.agents/skills/`. [CONTRIBUTING.md](CONTRIBUTING.md#a-coding-agent-uses-many-tokens-here)
has the numbers, and ways to use fewer tokens. Using factcheck on your own
repository does not load these files.

Coding agents start at [AGENTS.md](AGENTS.md), and people at
[CONTRIBUTING.md](CONTRIBUTING.md) and
[Working in this repo](wiki/internals/working-in-this-repo.md).
`scripts/check` runs the tests and the self-check.
[Developing factcheck](wiki/internals/developing.md) says what CI and the
git hooks run, and
[Design notes](wiki/internals/design-notes.md#design-notes-worth-keeping)
records decisions made after a bug.

## License

MIT -- see [LICENSE](LICENSE).

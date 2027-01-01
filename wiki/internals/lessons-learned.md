# Lessons learned

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists mistakes that were made while working on factcheck, with
the rule that prevents each one. The lessons are grouped by the moment at
which they apply, so read the group for the work that you are about to do.

Each entry has these parts:

- **a number**, such as `§3`. It never changes, because other files cite
  it;
- a title and the rule;
- **Seen**, what happened, with the commits that corrected it;
- **Home**, the file that states the rule for the people who need it;
- **Enforced**, the test or check that catches the mistake, or "none".

## Contents

- [Before you write or change a check](#before-you-write-or-change-a-check)
- [Before you change the tests, CI or the package](#before-you-change-the-tests-ci-or-the-package)
- [Before you change a script that deletes or merges](#before-you-change-a-script-that-deletes-or-merges)
- [Add a lesson](#add-a-lesson)

## Before you write or change a check

- **§2** A default is not one repository's convention — A default that suits only one repository belongs in that repository's config. Seen: 2026-11-05, `contents`, `siblings`, `docrefs` and `lessons-index` had file names from the repository factcheck came from as defaults (152799d, 72f032c). Home: `AGENTS.md`. Enforced: none.
- **§3** A check that did not run found nothing — Refuse a check that is switched off or could not run, and never print that it found nothing. Seen: 2026-11-06, naming a switched-off check printed `no findings`, although nothing had run (8d58a55). Home: `factcheck/cli.py`. Enforced: `tests/test_bundled.py`; `tests/test_registry.py`.
- **§8** Two readers of one setting drift apart — Checks that read the same setting or text call one shared function, which reads every configured entry. Seen: 2026-12-21, `docrefs` and `skill-files` read only the first of several skills directories, and `skill-files` knew one of the two justfile names (d26b06f, b8df1ac, b64481b). Home: `wiki/internals/adding-a-check.md`. Enforced: none.
- **§9** A glob follows symlinks — Pass the result of a glob through `without_symlinks`, as scopes do. Seen: 2026-12-21, five checks that glob a directory read symlinked files twice (07ba4bf). Home: `wiki/internals/design-notes.md`. Enforced: tests of the checks that were corrected, such as `tests/test_rules.py`.
- **§10** An unreadable file has to be named — Read a document through `read_text`, which names the file in its error. Seen: 2026-12-21, a file that is not UTF-8 ended the run with a traceback that did not name it (a03aeec). Home: `factcheck/textfile.py`; `wiki/internals/adding-a-check.md`. Enforced: `tests/test_cli_root.py`.
- **§11** A setting that nothing reads looks like it works — List each config key of a bundled plugin, so that setting it while the plugin is off fails. Seen: 2026-12-21, settings of a bundled plugin that was switched off were accepted, and nothing read them (0381092, 998fe83). Home: `wiki/internals/adding-a-check.md`. Enforced: `tests/test_bundled.py`.
- **§12** Python and git end lines differently — Split a document with `split_lines`, which ends a line only at a newline. Seen: 2026-12-22, line numbers were too high after a form feed, because `str.splitlines` splits there too (8bfc057). Home: `wiki/internals/adding-a-check.md`; `factcheck/textfile.py`. Enforced: `tests/test_line_numbers.py`.
- **§13** Writing one region moves the others — Read the line ranges of a file again after each write with `splice`, because a range that ends further down is out of date. Seen: 2026-12-28, `fix-portals`, then called `fix-blocks`, wrote a portal inside another one and then used the old range of the outer one, so old text stayed in the file and the command printed `updated` (6e8f211). Home: `factcheck/markers.py`. Enforced: `tests/test_portals.py`, for `fix-portals`.
- **§14** A stricter check of the config refuses what works — Before you refuse a value in the config, run each form that the book documents and that a check can use. Seen: 2026-12-29, a new check of whole sections refused `[[review-age]]`, which the book documents for several watches (8b859c4, 090a2f8). Home: `factcheck/configtypes.py`. Enforced: `tests/test_configtypes.py`, for the examples in the book.
- **§15** A rewrite keeps the line endings — Write a changed document through `write_text` in `factcheck/textfile.py`, not `Path.write_text`. Seen: 2026-12-31, each fixer that rewrote a document turned its CRLF line endings into line feeds, also outside the lines that it changed. Home: `factcheck/textfile.py`. Enforced: `tests/test_line_endings.py`.

## Before you change the tests, CI or the package

- **§1** A test in a git hook acts on the wrong repository — Clear the variables that git exports to a hook before a test runs git. Seen: 2026-10-31, a test run from a git hook wrote a made-up identity into the shared repository's config, because it inherited `GIT_DIR`. Home: `AGENTS.md`; `tests/__init__.py`. Enforced: `tests/test_git_env_isolation.py`.
- **§6** A shallow clone has no history — A check that reads git history refuses a shallow clone, and its CI job fetches the full history. Seen: 2026-12-08, CI checked out one commit, and a table built from git history could not be rendered (548c63d). Home: `.github/workflows/ci.yml`; `wiki/meta/scripts/recent_pages.py`. Enforced: `tests/test_wiki_recent_pages.py`, for the recent-pages tables.
- **§7** A package list written by hand goes stale — Find the packages to install at build time instead of listing them, and run the installed command in CI. Seen: 2026-12-10 and 2026-12-20, files listed by hand for the package left some out, and the installed command failed while the checkout worked (9cd5a0a, 12b6393). Home: `pyproject.toml`; `.github/workflows/ci.yml`. Enforced: the `install` job in `.github/workflows/ci.yml`.

## Before you change a script that deletes or merges

- **§4** A cleanup removes only what it made — A cleanup command removes only the worktrees that its own `new` command made. Seen: 2026-12-07, `scripts/worktree.py prune` treated every worktree under its directory as its own, including those of running subagents (653d26e). Home: `scripts/worktree.py`. Enforced: `tests/test_worktree.py`.
- **§5** A branch name does not identify a branch — Take what to delete from the merged PR's head commit and the full ref name, never from the branch name alone. Seen: 2026-12-08, `prune` counted a new branch as landed when it reused a merged branch's name, and `ship.py land` deleted by short name, which can also match a tag (8b05161, 0166759). Home: `scripts/ship.py`; `scripts/worktree.py`. Enforced: `tests/test_ship.py`; `tests/test_worktree.py`.

## Add a lesson

Add a lesson when a mistake got as far as a commit, a consumer or CI, and a
rule would have prevented it. If a test or a check now makes the mistake
impossible, still add it if somebody can make the same mistake elsewhere.

1. Write the rule in the file a person or agent reads while doing that
   work: `AGENTS.md`, a skill, a wiki page, or the docstring of the script.
2. Take the next free number, and add the entry to the group where the
   lesson applies. Never change the number of an entry, and never use the
   number of a removed entry again. Give the date, what went wrong in one
   sentence, and the commit that corrected it.
3. Run `scripts/check`. The `lessons-index` check reports a missing number
   or field, and a Home that names a file or skill that does not exist. It
   reports a REVIEW when the Home shares none of the rule's words, which
   usually means that step 1 was skipped. The `lesson-refs` check reports a
   file that cites a number without an entry.

See also: [design-notes.md](design-notes.md) ·
[known-limits.md](known-limits.md) · [internals index](00-INDEX.md)

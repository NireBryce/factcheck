# Lessons learned

_Last modified: 2026-12-24_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists mistakes made while working on factcheck, and the rule
each one led to. Read it before you change how a check reads its input,
how factcheck is installed, or a script that deletes branches or
worktrees. The rule itself is in the file under "Home"; this table is the
way to find it.

## Contents

- [Lessons](#lessons)
- [Add a lesson](#add-a-lesson)

## Lessons

| What happened | Rule | Home |
|---|---|---|
| 2026-10-31: a test run from a git hook wrote a made-up identity into the shared repository's config, because it inherited `GIT_DIR`. | Clear the variables that git exports to a hook before a test runs git. | `AGENTS.md`; `tests/__init__.py` |
| 2026-11-05: `contents`, `siblings`, `docrefs` and `lessons-index` had file names from the repository factcheck came from as defaults (152799d, 72f032c). | A default that suits only one repository belongs in that repository's config. | `AGENTS.md` |
| 2026-11-06: naming a switched-off check printed `no findings`, although nothing had run (8d58a55). | Refuse a check that is switched off or could not run, and never print that it found nothing. | `factcheck/cli.py` |
| 2026-12-07: `scripts/worktree.py prune` treated every worktree under its directory as its own, including those of running subagents (653d26e). | A cleanup command removes only the worktrees that its own `new` command made. | `scripts/worktree.py` |
| 2026-12-08: `prune` counted a new branch as landed when it reused a merged branch's name, and `ship.py land` deleted by short name, which can also match a tag (8b05161, 0166759). | Take what to delete from the merged PR's head commit and the full ref name, never from the branch name alone. | `scripts/ship.py`; `scripts/worktree.py` |
| 2026-12-08: CI checked out one commit, and a table built from git history could not be rendered (548c63d). | A check that reads git history refuses a shallow clone, and its CI job fetches the full history. | `.github/workflows/ci.yml`; `wiki/meta/scripts/recent_pages.py` |
| 2026-12-10 and 2026-12-20: files listed by hand for the package left some out, and the installed command failed while the checkout worked (9cd5a0a, 12b6393). | Find the packages to install at build time instead of listing them, and run the installed command in CI. | `pyproject.toml`; `.github/workflows/ci.yml` |
| 2026-12-21: `docrefs` and `skill-files` read only the first of several skills directories, and `skill-files` knew one of the two justfile names (d26b06f, b8df1ac, b64481b). | Checks that read the same setting or text call one shared function, which reads every configured entry. | `wiki/internals/adding-a-check.md` |
| 2026-12-21: five checks that glob a directory read symlinked files twice (07ba4bf). | Pass the result of a glob through `without_symlinks`, as scopes do. | `wiki/internals/design-notes.md` |
| 2026-12-21: a file that is not UTF-8 ended the run with a traceback that did not name it (a03aeec). | Read a document through `read_text`, which names the file in its error. | `factcheck/textfile.py`; `wiki/internals/adding-a-check.md` |
| 2026-12-21: settings of a bundled plugin that was switched off were accepted, and nothing read them (0381092, 998fe83). | List each config key of a bundled plugin, so that setting it while the plugin is off fails. | `wiki/internals/adding-a-check.md` |
| 2026-12-22: line numbers were too high after a form feed, because `str.splitlines` splits there too (8bfc057). | Split a document with `split_lines`, which ends a line only at a newline. | `wiki/internals/adding-a-check.md`; `factcheck/textfile.py` |

## Add a lesson

Add a row when a mistake got as far as a commit, a consumer or CI, and a
rule would have prevented it. A mistake that a test or a check now makes
impossible still gets a row if the same mistake can be made elsewhere.

1. Write the rule in the file a person or agent reads while doing that
   work: `AGENTS.md`, a skill, a wiki page, or the docstring of the script.
2. Add the row, newest last. Give the date, what went wrong in one
   sentence, and the commit that fixed it.
3. Run `scripts/check`. The `lessons-index` check fails a row whose Home
   is empty or names a file or skill that does not exist. It reports a
   REVIEW when the Home shares none of the rule's words, which usually
   means that step 1 was skipped.

See also: [design-notes.md](design-notes.md) ·
[known-limits.md](known-limits.md) · [internals index](00-INDEX.md)

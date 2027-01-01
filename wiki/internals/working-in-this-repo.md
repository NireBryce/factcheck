# Working in this repo

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page gives a person the procedures for changing factcheck: setting
up a clone, making and testing a change, landing it, releasing, reporting
a bug, and editing the docs. Each section stands on its own, so you can
open the page at the task you have. `AGENTS.md` holds the rules behind
these steps, and the skills under `.agents/skills/` hold the longer
versions that agents follow.

## Contents

- [Quick facts](#quick-facts)
- [Set up a clone](#set-up-a-clone)
- [Make a change](#make-a-change)
- [Open a PR](#open-a-pr)
- [Merge a PR](#merge-a-pr)
- [Promote and release](#promote-and-release)
- [Report or investigate a bug](#report-or-investigate-a-bug)
- [Edit the docs](#edit-the-docs)
- [Fix a failing check](#fix-a-failing-check)
- [Work with an agent](#work-with-an-agent)
## Quick facts

- Every change reaches `experimental`, the default branch, through a PR.
  `main` moves only when the maintainer merges a promotion PR.
- `scripts/check` runs everything that CI's `test` jobs run. Every commit
  must pass it, not only the last one.
- The code uses Python 3.11 syntax and the standard library, with no
  dependencies, including development ones.
- Merge with a merge commit. Don't squash or rebase.
- A hard finding fails the run. A `REVIEW` finding asks a person to look
  and does not fail it by itself.
- Text between `generated` or `block` marker comments is written by a
  command. Edit its source, then run the command.
- For your own work, use plain `git commit` and `gh pr create`. The
  `commit` and `pr` commands of `scripts/ship.py` are for agents. Its
  `each`, `ready`, `land` and `release` commands suit anyone.

## Set up a clone

You need git, bash and Python 3.11 or newer. The GitHub CLI, `gh`, is
needed for the PR commands below.

```sh
git clone https://github.com/NireBryce/factcheck
cd factcheck
git config core.hooksPath .githooks
scripts/check
```

Clone the full history. In a shallow clone, `scripts/check` fails with
`GEN ERROR` because the recent-pages tables read each page's creation
date from git; `git fetch --unshallow` fixes it.

The `git config` line turns on the hooks, which run `scripts/check`
before each push. [Developing factcheck](developing.md) says what else
they do, and how to get a shell with Python 3.11 if you use Nix.

## Make a change

<!-- retells: use-a-worktree#how skill=9293f2f7 here=acad9ea3 -->
<!-- retells: ship#2-branch-commit-and-open-the-pr skill=718ff633 here=acad9ea3 -->

1. **Start a branch from `origin/experimental`**, named with a type
   prefix such as `feat/`, `fix/` or `docs/`:

   ```sh
   git fetch origin
   git switch --no-track -c fix/anchor-slugs origin/experimental
   ```

   If an agent session is using the same clone, work in a separate
   worktree, so that neither of you changes the files under the other.
   This command creates one and prints its path:

   ```sh
   scripts/worktree.py new fix/anchor-slugs
   ```

2. **Make the change, with its test and its docs.** A new check needs a
   test that feeds it the case it is meant to catch
   ([adding a check](adding-a-check.md)). Search the README, the book and
   the wiki for any name you changed, and correct them in the same
   change ([Edit the docs](#edit-the-docs)).
3. **Test it.** Run one module while you work, and `scripts/check` before
   you commit:

   ```sh
   python3 -m unittest tests.test_anchors
   scripts/check
   ```

4. **Commit.** Start the first line with `feat:`, `fix:`, `docs:`,
   `chore:` or `test:`, and keep it under 72 characters. In the body, say
   why the change was needed and how you checked it. An agent's commit
   also carries `Co-Authored-By: <agent>`, with no model name or email.

`AGENTS.md`, "Conventions", has the code rules, such as descriptive
variable names and overridable defaults.

### Say how far you tested

The repository names four levels of verification, called rungs. State the
highest one you reached in the commit and the PR, because each finds
problems the one before it cannot.

| Rung | How to reach it |
|---|---|
| Tests pass | the tests in `scripts/check` succeed |
| Self-check passes | the last step of `scripts/check`, factcheck run on this repository's docs, reports no hard finding |
| Parity on a consumer | you ran factcheck on a repository that uses it, before and after the change, and compared the findings |
| Used | that repository's CI ran the revision |

A change to what a check reports should reach the third rung. Run these
from the factcheck checkout, the first on `origin/experimental` and the
second on your branch, and explain each difference in the PR:

```sh
python3 -m factcheck check --root ../consumer > /tmp/before.txt
python3 -m factcheck check --root ../consumer > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```

## Open a PR

<!-- retells: ship#1-fetch-then-check-that-everything-passes skill=d9117ce0 here=8d7751b2 -->
<!-- retells: ship#2-branch-commit-and-open-the-pr skill=718ff633 here=8d7751b2 -->

1. If the branch has several commits, check each one separately:

   ```sh
   scripts/ship.py each
   ```

   It prints `ok` or `FAIL` for each commit.
2. Push the branch and open the PR against `experimental`:

   ```sh
   git push -u origin fix/anchor-slugs
   gh pr create --base experimental
   ```

3. Fill in the template's headings. Under "Why", state the problem the
   change answers. Under "Verified", name the rung. Delete a heading that
   doesn't apply.

Write each paragraph and list item of the body on one line, because
GitHub shows a newline inside a paragraph as a line break.

After adding commits, compare the body with the diff again, because
file names, counts and claims written for the first commit go stale.

Skill `ship` has the full procedure, and skill `review` lists what to
look for when reading someone's PR.

## Merge a PR

<!-- retells: ship#3-check-readiness-then-ask skill=b5160bd5 here=10cf8e4e -->
<!-- retells: ship#4-merge-then-delete-the-branch-only-after-a-yes skill=7f83e6d0 here=10cf8e4e -->
<!-- retells: ship#stacked-prs skill=a4dd9797 here=10cf8e4e -->
<!-- retells: ship#a-pr-branch-that-conflicts-with-experimental skill=654ee9f6 here=10cf8e4e -->

This section is for the maintainer. Merging needs write access.

```sh
scripts/ship.py ready 123
scripts/ship.py land 123 --head <commit>
```

`ready` waits for CI, then prints READY or the reasons the PR is not
ready, and the exact `land` command. `land` merges that commit, deletes
the branch, and updates your local `experimental`. If someone pushed
after `ready` ran, `land` refuses, and you run `ready` again.

To merge on GitHub instead, choose "Create a merge commit". GitHub also
offers squash and rebase on `experimental`, but a squash joins commit
messages that hold separate reasons, and a rebase gives commits new ids,
which makes a PR stacked on the branch show them twice.

`ready` always refuses a PR from a fork, because `land` deletes the head
branch by name. Merge a fork's PR on GitHub.

Two cases need an extra step:

- **The branch conflicts with `experimental`.** Merge
  `origin/experimental` into the branch, fix the conflicts, run
  `scripts/check` and push. Regenerate a generated table
  ([Edit the docs](#edit-the-docs)) instead of merging its rows by hand.
- **Another PR is based on this branch.** Point that PR at `experimental`
  first, with `gh pr edit <n> --base experimental`.

## Promote and release

<!-- retells: ship#promoting-to-main skill=ef94a516 here=31a3547f -->

This section is for the maintainer. `main` is the known-good branch that
consumers pin, and release tags go on it. Skill `ship`, "Promoting to
`main`", has the details.

1. List what the promotion would carry:

   ```sh
   git fetch origin
   git log --oneline origin/main..origin/experimental
   ```

2. Open a PR from `experimental` to `main`, titled `promote: <what was
   verified>`. In the body, say what landed since the last promotion and
   the highest rung reached.
3. When CI passes, merge it with a merge commit, and keep the
   `experimental` branch. `ship.py ready` and `land` refuse this PR, so
   use `gh pr merge <n> --merge` or GitHub.
4. To release, first check that the version is right in both
   `pyproject.toml` and `factcheck/__init__.py`. Change it through a PR
   to `experimental` before the promotion; a test fails when the two
   differ. Then tag the promotion's merge commit on `main` and push the
   tag:

   ```sh
   git tag -a v<version> <merge commit>
   git push origin v<version>
   ```

   Don't move a tag after pushing it. Give a wrong release a new patch
   version.
5. Write the release notes with each paragraph on one line, then publish
   them:

   ```sh
   scripts/ship.py release v<version> notes.md
   ```

## Report or investigate a bug

<!-- retells: investigate-bug#steps skill=e9999aaa here=21154139 -->
<!-- retells: propose-issue#steps skill=11bdccc3 here=21154139 -->
<!-- retells: propose-issue#the-issue-body skill=9138e289 here=21154139 -->
<!-- retells: git-archaeology#steps skill=aa653223 here=21154139 -->

1. Search for an existing report, using the finding's tag or the error
   text:

   ```sh
   gh issue list --repo NireBryce/factcheck --state all --search "BROKEN ANCHOR"
   ```

2. Reproduce it with the document that triggered it. A test document
   written from a description can miss what made the real one fail.
3. File an issue that opens with what is wrong and where, then shows the
   command and its output. If you haven't confirmed the cause in the code
   or with a reproduction, write "likely".
4. Fix it with a test that contains the failing input.

Before you post, look for text shaped like `owner/repo#123`. GitHub turns
it into a link that notifies the other project.

To find when something was added or removed, search the text across every
path instead of asking for one file's log, which misses commits made
before a rename:

```sh
git log --all --format='%h %cs %s' -S 'exact text from the line'
```

Skills `investigate-bug`, `propose-issue` and `git-archaeology` cover
these steps.

## Edit the docs

<!-- retells: wiki-sync#when-it-is-needed skill=042d8809 here=a31184f8 -->
<!-- retells: wiki-sync#procedure skill=8e8f3e99 here=a31184f8 -->

Keep each fact in one place and link to it from the others.

| To document | Edit |
|---|---|
| What a check does, a config key or a command | the book's reference chapters, under `book/src/` |
| How to use factcheck, by example | the book's first chapters |
| A guide for someone running factcheck on their repository | `wiki/guides/` |
| How factcheck's code works, or how to change it | `wiki/internals/` |
| A rule for every change | `AGENTS.md` |
| A procedure an agent should follow | a skill, by skill `new-skill` |
| A term this repository made up | `wiki/concepts/recent.md`, by skill `wiki-concepts` |

To edit a wiki page:

1. Change the text, and set `_Last modified:_` to today's date.
2. If the page has a `<page>-for-agents.md` sibling, make the matching
   edit there. If it has a `## Quick facts` section, update that.
3. If you changed a heading, run
   `python3 -m factcheck fix-contents <page>`, on that page only.
4. Run `scripts/check`.

Some sections, this one included, retell a skill, and a `retells` comment
under the heading names it. When you change the section, read the skill
and correct it if it now disagrees, then run
`python3 -m factcheck fix-retells <page>` to record that you compared
them. The same applies when you change a skill.

For a new page, follow skill `new-wiki-page`. For the book, see
[maintaining the book](maintaining-the-book.md).

These commands rewrite the text that no one edits by hand:

| Text | Edit | Then run |
|---|---|---|
| Between `generated:` markers | the source the marker names | `python3 -m factcheck fix-generated <page>` |
| Between `block:` markers | the file in `.agents/blocks/` | `python3 -m factcheck fix-portals <pages>` |
| References to a file you moved | nothing: move it with `git mv` | `python3 -m factcheck fix-refs dry-run`, then `apply` |

Write for a contributor who hasn't seen the repository's history. Lead
with the instruction or fact, then give the reason. `AGENTS.md`, "Write
plainly", has the full rules, and
[the examples page](../meta/claude-language-examples.md) shows rewrites.

## Fix a failing check

Read the finding's advice first: the run prints it after the findings, on
a line that starts with `->`. These are the failures a docs or code
change is most likely to cause:

| What you see | What to do |
|---|---|
| `STALE GENERATED` | Run `python3 -m factcheck fix-generated <page>`. |
| `GEN ERROR` naming a shallow clone | Run `git fetch --unshallow`. |
| `EMPTY HAND CELL` | Fill in the hand-written cells of the new table row. |
| `STALE CONTENTS` or `MISSING CONTENTS` | Run `python3 -m factcheck fix-contents <page>`. |
| `STALE SIBLING` | Edit the `-for-agents` page too, then update its date. Changing only the date hides the missing edit. |
| `STALE RETELLING` | Compare the page's section with the skill it names, correct either one, then run `python3 -m factcheck fix-retells <page>`. |
| `PORTAL DRIFT` | Make the edit in `.agents/blocks/`, then run `python3 -m factcheck fix-portals <page>`. |
| `BROKEN LINK` or `BROKEN ANCHOR` | Correct the link, or restore the heading it points to. |
| `CONCEPTS` | Follow the table of findings in skill `wiki-concepts`. |
| A one-character variable name | Rename it to say what it holds. |
| `tests/test_book_walkthrough.py` fails | A chapter quotes output that changed. Update the chapter in the same commit. |
| CI's `trailers` job fails on a trailer | An agent's trailer has a model name or email. Reword the commit to `Co-Authored-By: Claude`. |
| CI's `trailers` job fails on the PR body | An agent wrote a commit in the PR. Add the line that the job's log gives to the top of the body. |

If a check fails only in CI, find the line in the job log that names the
cause, then reproduce that difference on your machine. CI runs Python
3.11, 3.13 and 3.14, so a different Python version is a common
difference.

If a finding is wrong about a correct document, fix the check instead of
rewording the document to avoid it.

## Work with an agent

An agent in this repository follows `AGENTS.md` and picks a skill from
your request. These phrases select the common ones:

| Say | The agent will |
|---|---|
| "commit this" | commit, without pushing |
| "open a PR" | open the PR and stop |
| "push" or "ship it" | open a PR to `experimental`, wait for CI, then ask you once about merging it and deleting the branch |
| "review this" | check the change against skill `review` |
| "hand this off" | commit the work and open a PR whose body tells a new session where to continue |
| "audit the docs" | compare what the docs claim with the code, then correct them |
| "make this plainer" or "trim this" | rewrite the wording, or shorten the text, without changing what it says |

When it reports back, check two things: the rung it reached, and the
section headed "Choices I made that you didn't ask for", which lists each
judgment call and how to reverse it.

An agent files issues and PRs only in this repository unless you ask for
a specific filing elsewhere. The [skills index](../meta/skills-index.md)
lists every skill.

See also: [developing factcheck](developing.md) ·
[internals index](00-INDEX.md)

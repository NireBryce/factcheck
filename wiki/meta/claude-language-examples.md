# Claude language examples

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page collects pairs of text: a passage as an agent wrote it, and
the same passage rewritten to read plainly. Each pair names the habit it
shows. The rules are in `AGENTS.md`, "Write plainly", and skill
`plain-prose` is the procedure for applying them to existing text.

Add a pair when a reviewer or the user rewrites agent text and the
habit is not on this page yet. Copy both versions as they were, and say
in one line what changed. The first pairs were copied on 2026-12-22
from nixos-configs' page of the same name, which also records rewrites
of factcheck's own PR bodies.

## Contents

- [Quick facts](#quick-facts)
- [A section that only gives provenance](#a-section-that-only-gives-provenance)
- [A narrated sequence](#a-narrated-sequence)
- [A heading that names the text's own purpose](#a-heading-that-names-the-texts-own-purpose)
- [A sentence that explains why the evidence matters](#a-sentence-that-explains-why-the-evidence-matters)
- [A reason told as one consumer's wish](#a-reason-told-as-one-consumers-wish)
- [A reason that describes the feature](#a-reason-that-describes-the-feature)
- [A table cell that finishes its column header](#a-table-cell-that-finishes-its-column-header)
- [A problem stated as if the tool still has it](#a-problem-stated-as-if-the-tool-still-has-it)
- [A nickname the reader has not met](#a-nickname-the-reader-has-not-met)
- [A sentence the reader has to decode](#a-sentence-the-reader-has-to-decode)
- [A pronoun whose referent is out of sight](#a-pronoun-whose-referent-is-out-of-sight)
- [A saying in place of an instruction](#a-saying-in-place-of-an-instruction)
- [A contrast that adds nothing](#a-contrast-that-adds-nothing)
- [A sentence that needs its heading](#a-sentence-that-needs-its-heading)

## Quick facts

Each habit below has its before and after further down.

- State provenance in one dated line, not in a section.
- Give steps a reader can repeat, not the story of one session.
- Open with the instruction, not a heading that announces it.
- State the consequence; leave out "that matters because".
- In a "Why", give the general problem first and one consumer as the
  example.
- In a "Why", say what was wrong before the change, not what the feature
  does.
- Make a table cell a full sentence that reads without its header.
- When a tool reports a problem, don't write that nothing does. Name what
  stays silent, or write "without the tool".
- Name the thing itself, not a nickname the reader has not met.
- Say directly what happens and why, so that the reader does not have to
  work it out.
- Repeat the noun when "it", "neither" or "the others" refers to an
  earlier sentence.
- Write the instruction, not a saying that implies it.
- Drop "and not Y" when "X" already says everything.
- Write each sentence so that it reads without its heading.

## A section that only gives provenance

Before, a section of an issue body:

```
## Where it came from

The skills work on 2026-12-15, where the command was moved to pass
`skill-files`.
```

After, one line under the issue's Problem section:

```
Moved out of the fence on 2026-12-15 to pass `skill-files`.
```

The section heading and the sentence without a verb are gone; the fact
is one dated line.

## A narrated sequence

Before:

```
To clear it, the agent had to check by hand that no git process was
running, read the lock's mtime, delete it, run the export again (it
committed but the push was rejected because the remote had moved), and
run it a third time to pull, rebase and push.
```

After:

```
Clearing it took three steps: confirm no git process is running
(`pgrep -a git`), delete the lock, run the export twice (the first push
was rejected because the remote had moved).
```

The steps are a list a reader can repeat, with the command, rather than
the story of one session.

## A heading that names the text's own purpose

Before:

```
## What this tracks

When factcheck lets a scope put the line at the bottom, turn that check on
for the skills.
```

After, as the issue's opening sentence:

```
Turn on factcheck's `dates` check for skills once upstream lets a scope put
the line at the bottom.
```

The instruction comes first and names the check; the heading that only
announced it is gone.

## A sentence that explains why the evidence matters

Before:

```
That matters because a session that reads agent-written text as the
user's decision treats an earlier session's guess as settled.
```

After, with the consequence stated directly:

```
A session that reads an agent's text as the user's decision treats an
earlier guess as settled.
```

"That matters because" adds nothing the consequence does not already
say.

## A reason told as one consumer's wish

From a factcheck PR body's "Why" section. The reader maintains
factcheck, not the consumer, and has not met the consumer's plan or the
term "generated region" in this context. The last sentence leaves out
what "it" and "from config" refer to.

Before:

```
nixos-configs wants its AGENTS.md "Write plainly" section copied into a
wiki style guide, with AGENTS.md staying the source. A generated region
can do that only through a repo plugin that hard-codes both files. A
mirror does it from config.
```

After, the general problem first, the consumer as the example:

```
A repo can keep the same passage in two files, such as a rule in
AGENTS.md that a wiki page repeats. Today the only way to check that the
copy still matches is to write a plugin that registers a generated region
and hard-codes both paths. A mirror names the two regions in the config,
so any repo can check a copy without writing Python.
```

## A reason that describes the feature

From a second factcheck PR body, with the same fault as the pair above:
the reason describes the feature and leaves out the problem it solves.

Before:

```
A mirror links two places. A library lets one passage appear in any
number of files, with one file to edit.
```

After:

```
A passage repeated in three or more files needs one mirror per copy,
each pointing at whichever file holds the original. With a library, the
passage lives in a file of its own, and every copy is checked against
that file.
```

## A table cell that finishes its column header

From factcheck's README checks table, where the column was headed
"claims it checks". Each cell only made sense read as the end of that
header, and a reader scanning the rows met a fragment such as the one
below. The user pointed this out. The column is now headed "what it
checks", and each cell opens with a full sentence.

Before:

```
| `conflicts` | a merge left its conflict markers in a doc: a
`<<<<<<<` or `>>>>>>>` line, ... Hard in prose, REVIEW inside fenced
code; ...
```

After:

```
| `conflicts` | Reports conflict markers that a merge left in a doc:
a `<<<<<<<` or `>>>>>>>` line, ... A finding in prose is hard, and one
inside fenced code is a REVIEW. ...
```

## A problem stated as if the tool still has it

These passages are from this repository's own docs. They were rewritten on
2026-12-22, after the user pointed out the one in the README. Most of the
"before" passages state a problem in the present tense beside text about
the tool that reports it. A reader takes "nothing reports it" to include
that tool, and concludes that the tool is broken.

To fix one, name what stays silent (git, the renderer, another program) or
give the condition ("in a repository without factcheck"), then say what
the tool does. Keep a sentence such as "nothing runs `fix-portals` for you"
when it describes something the tool really does not do.

**The silent tool is not named.** Each "before" stands next to a sentence
saying what factcheck does.

In `README.md`: the rewrite names git as the tool that does not check, and
limits the problem to "without factcheck".

Before:

```
Renaming or deleting a file, or changing a config value, does not
update the prose that mentions it, and nothing flags the stale text.
factcheck finds those mentions.
```

After:

```
When someone renames or deletes a file, or changes a config value, git
does not check the prose that mentions it. Without factcheck, a stale
mention stays until a reader notices it. factcheck finds those mentions.
```

In `book/src/introduction.md`: the rewrite limits the problem to "a
repository without factcheck".

Before:

```
Prose goes out of date without any error. Renaming a file does not
update the sentences that name it, and nothing fails until a reader
follows the link. Run from a git hook or from CI, factcheck reports the
wrong claim when the change is committed, and exits with status 1.
```

After:

```
Git accepts a commit that renames a file and leaves the old name in the
docs. In a repository without factcheck, the wrong name stays there until
a reader notices it. Run from a git hook or from CI, factcheck reports the
wrong claim when the change is committed, and exits with status 1.
```

In `factcheck/__init__.py`: the rewrite names the tools that give no
error, then says what factcheck reports.

Before:

```
Docs go out of date without any error: a rename, a deleted file or a
changed config leaves the prose that describes it as it was, and nothing
reports the difference. factcheck extracts structured,
checkable facts from markdown (link targets, recipe mentions, page
conventions, set-claims like "enrolls host X") and compares them against
reality (the filesystem, a justfile, plugin-provided sources).
```

After:

```
When a rename, a deleted file or a changed config makes a doc wrong, git
and the markdown renderer give no error. factcheck reports many of these
mistakes: it extracts structured, checkable facts from markdown (link
targets, recipe mentions, page conventions, set-claims like "enrolls host
X") and compares them against reality (the filesystem, a justfile,
plugin-provided sources).
```

In `factcheck/checks/counts.py`: the rewrite says what git does not
compare, then says that this check compares it.

Before:

```
A change to the roster leaves the prose that counts it as it was, and
nothing reports the difference, so the check extracts the claim shapes
and compares them to a *counter*: a registered Python function (from a
plugin, e.g. a roster parser) or a config-declared value (`total = 5`,
or `{ glob = "..." }` counting files).
```

After:

```
Someone who adds a host to the roster can leave the old number in the
prose, and git does not compare the two. This check does: it extracts the
claim shapes and compares them to a *counter*: a registered Python
function (from a plugin, e.g. a roster parser) or a config-declared value
(`total = 5`, or `{ glob = "..." }` counting files).
```

In `factcheck/checks/config_keys.py`: the docstring belongs to the check
that reports the key, so "not an error anywhere" was false.

Before:

```
A check reads its settings with `cfg.section(name).get(key, default)`, so
a misspelled or renamed key is not an error anywhere: the check falls back
to its default and the setting silently does nothing. This check compares
the config with the keys that checks and fixers declare with `reads=`
(`registry.check`, `fixers.fixer`), plus the sections factcheck itself
reads (`CORE`), and reports the rest.
```

After:

```
A check reads its settings with `cfg.section(name).get(key, default)`, so
when a key is misspelled or renamed, that check runs with its default and
gives no error. `config-keys` reports the key: it compares the
config with the keys that checks and fixers declare with `reads=`
(`registry.check`, `fixers.fixer`), plus the sections factcheck itself
reads (`CORE`). A section or key that is in neither is a finding.
```

In `book/src/keeping-copies-in-step.md`: the original said that copies
drift, but not that git stays silent about it. The rewrite says both, then
says what factcheck does.

Before:

```
A copy edited by hand drifts from
its original the first time someone changes one and forgets the other.
factcheck reports a copy that differs from its source, and its fixers
rewrite the copy from the source when you run them.
```

After:

```
A copy stops matching its
original the first time someone changes one and forgets the other, and git
does not report the difference. factcheck does: it reports a copy that
differs from its source, and its fixers rewrite the copy from the source
when you run them.
```

In `book/src/generating-a-table.md`: the rewrite says that git does not
report the wrong table. The next sentences say what factcheck does.

Before:

```
Written by hand, such a table is wrong from the first
script someone adds without updating it.
```

After:

```
Written by hand, such a table is wrong as soon as
someone adds a script without updating it, and git does not report that.
```

**The silent tool is named, but easy to miss.**

In `factcheck/checks/recipes.py`: the reader could take the program name
`just` for the adverb. `factcheck recipes --help` prints this text.

Before:

```
Renaming or removing a recipe
breaks every doc that tells the reader to run the old name, and just
reports nothing until someone runs it.
```

After:

```
Renaming or removing a recipe
breaks every doc that tells the reader to run the old name. The `just`
program reports the old name only when someone runs it; this check
reports it in the doc.
```

In `book/src/walkthrough.md`: the rewrite opens with git, and says that
"both" means both links.

Before:

```
Neither change produces an error: git accepts the rename, and the pages
still render. A reader who follows either link from the README
now lands on a missing page or at the top of the install page. factcheck
reports both:
```

After:

```
Git accepts both changes without an error, and the pages still render.
A reader who follows either link from the README now lands on a missing
page or at the top of the install page. factcheck reports both links:
```

In `wiki/concepts/recent.md`: the rewrite says that mdBook is what prints
no warning.

Before:

```
An unlisted chapter is a file in the book's source directory that
`SUMMARY.md` does not link. mdBook builds only the chapters
`SUMMARY.md` links, so an unlisted chapter is left out of the published
book with no warning. The `book-summary` check reports one.
```

After:

```
An unlisted chapter is a file in the book's source directory that
`SUMMARY.md` does not link. mdBook leaves it out of the published book
and prints no warning. The `book-summary` check reports it.
```

In `plugins/book_summary.py`: the rewrite adds "without this check".

Before:

```
mdBook builds the book's table of contents from `SUMMARY.md` and renders
only the chapters it links. A chapter file that `SUMMARY.md` does not
link is left out of the built site with no warning, so a page can be
written, reviewed and merged without ever being published. This check
reports each such file (BOOK UNLISTED).
```

After:

```
mdBook builds the book's table of contents from `SUMMARY.md` and renders
only the chapters it links. It leaves out a chapter file that
`SUMMARY.md` does not link and prints no warning, so without this check a
page could be written, reviewed and merged but never published. This check
reports each such file (BOOK UNLISTED).
```

**The text does not say which problems are reported.** Neither passage
stands beside text about a tool that reports the problem.

In `.agents/skills/fact-hygiene/SKILL.md`: the rewrite says what is
missing, which is an error.

Before:

```
Someone renaming one of those later
has no way to know the sentence exists.
```

After:

```
Someone renaming one of those later
gets no error that points to the sentence.
```

In `.agents/skills/fact-hygiene/SKILL.md`: the rewrite says which old
names factcheck reports and which it does not.

Before:

```
a name in prose is a reference that breaks silently
when the thing it names changes.
```

After:

```
a name in prose stays as written when the thing it
names is renamed. factcheck reports a stale file path or skill name, but
no check that this repository turns on reports the old name of a check
or a config key in prose.
```

**A closed gap is told as a story.** The rewrite says what each check does
today.

In `factcheck/checks/anchors.py`: `factcheck anchors --help` prints this
text.

Before:

```
This is the check
`links` explicitly does not do, and the gap between them is where a wrong
anchor once sat unnoticed: the file existed, the fragment didn't, and no
check looked.
```

After:

```
The `links` check
tests only that the target file exists, so it passes a link whose file
exists and whose fragment does not; this check reports that link.
```

## A nickname the reader has not met

From the docstring of `tests/test_counts.py`, rewritten on 2026-12-22. A
reader who opens the file from a search does not know that "the ancestor
tool" elsewhere in the tests meant a nixos-configs script, or that a
"vacuous pass" is a run that reports nothing because nothing is set.

Before:

```
counts: the claim shapes against a counter, and the three counter
sources (plugin, config int, config glob) -- plus the rule that config
declarations win over registered plugins, and that an unconfigured repo
gets a vacuous pass.
```

After:

```
counts: the claim shapes compared with a counter, and the three sources
of a counter (plugin, config integer, config glob). A counter in the config
wins over a plugin's, and with none at all the check reports nothing.
```

A heading from the guide to adopting helen, in helen's wiki, rewritten on
2026-12-26. "Kind" is a word from helen's code that the page never
explains.

Before:

```
## Then the other kinds
```

After:

```
## Add rules, templates, hooks and workflows
```

## A sentence the reader has to decode

From helen's manual, in the chapter about sharing hooks. The reader has to
work out that the hook gives no sign of the problem, and that `check`
therefore reports it.

Before:

```
a hook
that nothing runs looks the same as one that has nothing to say. Take the entry out, and it
is reported:
```

After:

```
`check` also reports a hook that has no entry in the settings, because Claude Code gives
no error for it. To see this, save the old settings again as `.claude/settings.json`:
```

The rewrite names the command, the condition and the reason.

## A pronoun whose referent is out of sight

From the guide to adopting helen, in helen's wiki. "Neither" refers to two
folders in the sentence before it, and "touches" does not say what helen
leaves alone.

Before:

```
A skill that only this repository needs goes to `.helen/skills/local/<name>/`, or stays where
it is in `.agents/skills/`. helen touches neither.
```

After:

```
Keep a skill that only your repository needs. You can leave it in `.agents/skills/` or
move it to `.helen/skills/local/<name>/`. helen does not change skills in either place.
```

The rewrite says what does not change, and that it is the skills in both
places.

## A saying in place of an instruction

From helen's wiki, in a list of rules for scripts. The second sentence is
true, but does not say what to do.

Before:

```
- Delete only what the script made itself, or what it can prove has landed. The name of a branch
  proves nothing.
```

After:

```
- Delete a branch or a worktree only if the script created it, or if its commits are in
  the base branch. Do not decide from its name whether a branch was merged.
```

The rewrite gives the instruction, and says what counts as proof.

## A contrast that adds nothing

From the guide to writing an extension, in helen's wiki. The habit is "X,
and not Y", where X alone is the whole rule.

Before:

```
- **Give the command, and not a description of it.** "Run `make ci`" and not "run the usual
  checks".
```

After:

```
- Write the exact command. "Run `make ci`" is clear; "run the usual checks" is not.
```

The rewrite states the rule once, and shows a good and a bad example.

## A sentence that needs its heading

From helen's manual, under the heading "Network". A reader who skims past
the heading does not know what "none" is.

Before:

```
`check` and `list` use none.
```

After:

```
`list` and `check` do not use the network.
```

The rewrite names the network in the sentence.

# Claude language examples

_Last modified: 2026-12-22_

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

- [A section that only gives provenance](#a-section-that-only-gives-provenance)
- [A narrated sequence](#a-narrated-sequence)
- [A heading that names the text's own purpose](#a-heading-that-names-the-texts-own-purpose)
- [A sentence that explains why the evidence matters](#a-sentence-that-explains-why-the-evidence-matters)
- [A reason told as one consumer's wish](#a-reason-told-as-one-consumers-wish)
- [A reason that describes the feature](#a-reason-that-describes-the-feature)
- [A table cell that finishes its column header](#a-table-cell-that-finishes-its-column-header)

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

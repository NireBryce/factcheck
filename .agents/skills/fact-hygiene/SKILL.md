---
name: fact-hygiene
description: Keeps facts, dated status, cross-references and copied counts, versions or config values from going stale when you write them.
when_to_use: Writing a claim about a consumer repo or an external system, a status as of a date, a comment stating something about other code as current fact, or a count, version or config value copied from another file.
---

# Writing facts that stay accurate

## Applies to

This skill covers four kinds of claim, wherever you write them: in the
README, a docstring, a comment, a commit message or a PR body.

1. **A specific fact about something you can't see from here**, such as
   the layout of a consuming repository or how GitHub renders markdown,
   stated more confidently than you actually checked it.
2. **A status "as of `<date>`"** describing state that can change
   ("nixos-configs pins revision X", "every consumer has switched").
3. **A cross-reference stated as currently true** ("`docrefs` and
   `counts` both read this table"). Someone renaming one of those later
   has no way to know the sentence exists.
4. **A derived fact that a command or the cited file already provides**:
   the number of checks or tests, a line count, a version copied from
   `pyproject.toml`, or a config default copied from the code.

These are fine to write without special care: design rationale, dates
of events ("on 2026-10-30 X happened", which cannot go out of date),
plans and open questions that are labelled as such, and comments that
describe the code directly beside them.

## The rule

- **For kind 1:** state only what you observed during this session, by
  a method you can name (command output, a file you read). Anything else
  gets a qualifier in the same sentence, such as "unverified" or
  "assumed from ...".
- **For kind 2:** a date records when someone last checked, not that the
  claim is still true. If you can check it again now, do. If you can't,
  write "last checked `<date>`, not confirmed since".
- **For kind 3:** a name in prose is a reference that breaks silently
  when the thing it names changes. Before renaming or removing a check,
  a config key or a module, search the whole repository for the exact
  name, including docs and examples.
- **For kind 4:** don't write the value down. Point at the file or
  command instead (`factcheck checks` lists the checks), or list the
  items by name and leave out the number. Keep a number only when the
  number is itself the rule, is part of a dated record, is a PR or issue
  number, or is something a user types. factcheck's `docrefs` check
  flags bare counts; don't silence it with the opt-out comment when a
  pointer would work.

## When a claim turns out to be wrong

1. Search for every copy of it. Claims that sound like dated facts are
   the ones most often copied.
2. Fix every copy in the same change, correcting the stated confidence
   as well as the content.

## See also

- `git-archaeology`: find the commit behind a date you are about to
  cite.
- Adapted from nixos-configs' `fact-hygiene` skill, whose four kinds of
  claim came from one cleanup in that repository.

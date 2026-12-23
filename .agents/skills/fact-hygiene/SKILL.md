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
   gets no error that points to the sentence.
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
- **For kind 3:** a name in prose stays as written when the thing it
  names is renamed. factcheck reports a stale file path or skill name, but
  no check that this repository turns on reports the old name of a check
  or a config key in prose. Before renaming or removing a check, a config
  key or a module, search the whole repository for the exact name,
  including docs and examples.
- **For kind 4:** don't write the value down. Point at the file or
  command instead (`factcheck checks` lists the checks), or list the
  items by name and leave out the number. Keep a number only when the
  number is itself the rule, is part of a dated record, is a PR or issue
  number, is the reason a value was chosen, or is something a user
  types. Counts inside a `generated` region regenerate and are fine.
  factcheck's `docrefs` check flags bare counts; don't silence it with
  the opt-out comment when a pointer would work.

## Preventing it

1. For each specific noun in a sentence about why or how something is
   (a path, a version, a permission, a name), name the command or file
   from this session that showed it. If you can't, mark it inferred in
   the same sentence or leave it out.
2. Don't join two facts that were each true into one claim that nobody
   observed, such as a label from one comment plus a path from another.
3. Before copying forward a "status as of" line, check whether the fact
   could have changed. If you can check now, check instead of trusting
   the date.
4. If you can't check because you lack access, don't guess and don't
   stamp today's date. Write the open question down, or ask.
5. A precise detail or date beyond what you checked is a liability. A
   vaguer statement that is true outlives a sharper one that is false.
6. **Condensing a page into its `-for-agents` sibling removes
   qualifiers first, because they read as hedging.** Words such as
   "unverified", "not confirmed", "assumed from ..." and "last checked
   `<date>`, not confirmed since" state how confident the claim is, so
   carry them over unchanged. If there is no room for both the claim and
   its qualifier, drop the claim.
7. **When removing or renaming a name that other files might mention**
   (a check, a config key, a function), search the exact name across the
   whole repository, not only the files you touched. A mention that does
   not say "since removed" or "since renamed" shows it was missed.

## When a claim turns out to be wrong

1. Search for every copy of it. Claims that sound like dated facts are
   the ones most often copied.
2. Fix every copy in the same change, correcting the stated confidence
   as well as the content: write a verified current fact, or an explicit
   "unverified" or "not confirmed since `<date>`".
3. If a comment records why the wrong claim was believed, keep it. It
   stops the next reader from repeating the mistake.

## See also

- `wiki-sync`: finds and fixes every wiki page, siblings included, that
  a stale fact reached.
- `git-archaeology`: find the commit behind a date you are about to
  cite. An empty log for a path usually means the file was renamed.
- `wiki/meta/styleguide.md` ("Two audiences per page"): who verified a
  claim and when is narration and gets cut, but whether it was verified
  at all is a qualifier and stays (item 6 above).
- Adapted from nixos-configs' `fact-hygiene` skill, whose four kinds of
  claim came from one cleanup in that repository.

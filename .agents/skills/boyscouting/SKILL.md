---
name: boyscouting
description: Fixes small, local problems in files you're already editing, in the same commit as the main task.
when_to_use: Noticing a stale comment, dead import, unused variable or similar small flaw in a file you're changing for another reason.
---

# Boyscouting

"Boyscouting" means leaving code a little better than you found it, by
fixing small problems in the files you are already working on.

## Applies to

You are editing a file as part of a real task and notice something
small and local: an out-of-date comment, an unused import, a badly
named variable, or a short block of code that is duplicated. It does not apply to the following cases:

- a defect worth tracking: use `propose-issue`;
- a README or book claim that your own change made out of date: fix it as part
  of the change (AGENTS.md, "A change that makes the README or the book
  stale");
- a wiki page that your own change made out of date: `wiki-sync`, in the
  same change;
- an intentional broad cleanup: say that is what you are doing and make
  it the task.

## The rule

Fix only what your diff already touches or what sits directly next to
it. Put the fix in the same commit as the main task, and mention in the
commit body that it is incidental.

## What qualifies

- The fix is small, clearly correct, and can be reviewed in a few
  seconds next to the main change.
- It is in a file you are already editing, on or near lines you are
  changing. If you would have to open a file you otherwise wouldn't, it
  is a separate task.
- It changes no behaviour, no finding a check reports, and no part of
  the plugin API. If you cannot tell whether it changes behaviour, it
  needs proper verification and is not a quick tidy-up.

## What doesn't

- **A real bug does not qualify**, however small, once you can
  describe how it fails. Use `propose-issue` instead, unless the user is present and tells you to fix
  it now.
- **Don't rename or restructure code** just because you would have
  written it differently.
- **Don't change a file you were not going to touch.**

## Why the boundary

The project has one maintainer, and a diff that grows past its purpose
is harder to review. A fix for one check that also reformats an
unrelated module hides the real change. A small fix that is labelled in
the commit message fits in a single-purpose branch.

## Steps

1. Notice something small in a file you are already changing.
2. If fixing it would need another file or change behaviour, stop, and
   either use `propose-issue` or mention it to the user.
3. Make the fix, keeping it minimal and local.
4. Mention it in your report ("also removed an unused import in the
   same file") and add a short note to the commit body, not to the
   summary line.
5. If it is bigger than a drive-by (more than a few lines, or a second
   file), propose it separately instead.

## See also

`propose-issue`, for problems you notice but don't fix. Adapted from
nixos-configs' `boyscouting` skill.

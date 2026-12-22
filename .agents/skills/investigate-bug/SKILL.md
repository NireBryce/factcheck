---
name: investigate-bug
description: Checks whether a reported bug or symptom is already a tracked thread before you investigate it.
when_to_use: Someone reports a false finding, a missed finding, a crash or odd output, before reproducing or diagnosing it.
---

# Checking before investigating

## Applies to

Someone reports a false finding, a missed finding, a traceback, or
output that looks wrong, and you are about to reproduce or diagnose it.
Do this **before** you start. It does not apply when you are deciding
whether to write up something you found yourself (use
`propose-issue`), or when the user already points you at the cause.

## Why

In the repository factcheck came from, hours were spent working out a
bug again during a session when it had already been written up two days
earlier, one link away from the docs index (nixos-configs §39, that
repository's issue 72). A line in the docs saying "check first" did not
make anyone check; a skill that is triggered by the situation does.

## Steps

1. **Before reproducing anything**, search using a few words from the
   report, such as the finding's tag, the error text, or the check
   name:

   ```sh
   gh issue list --repo NireBryce/factcheck --state all --search "<keywords>"
   git log --all --oneline -i --grep "<keywords>"
   grep -rn "<keywords>" README.md AGENTS.md book/ tests/ examples/
   ```

   A finding that appears only in a consuming repository may come from
   that repository's config or plugins. Look there as well, but only
   read; don't file anything there (see `propose-issue`).
2. **If you find a match**, read it in full and continue from where it
   left off. If it is out of date or wrong, correct it rather than
   starting a separate investigation.
3. **If you find nothing**, reproduce the problem with the reporter's
   actual input, not with a fixture you wrote from their description
   (AGENTS.md; nixos-configs §50). Treat the reporter's explanation of
   the cause as a guess until the code or the reproduction confirms it
   (§51). Once you have a diagnosis, don't leave it only in your reply:
   propose an issue, and add the failing input as a fixture test along
   with the fix.
4. **Be precise about "fixed" and "verified".** A fix with a passing
   fixture test has reached *tests pass*. It reaches *parity on a
   consumer* only when the reporter's repository produces the correct
   findings.

## See also

`propose-issue`. Adapted from nixos-configs' `investigate-bug` skill.

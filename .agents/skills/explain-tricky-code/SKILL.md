---
name: explain-tricky-code
description: Writes comments for a module or function whose design isn't obvious, covering what it does, why it's shaped that way, and what breaks if it changes.
when_to_use: Asked to explain code like a talk, make comments clearer for newcomers, or redo a comment rewrite that is still confusing.
---

# Explaining tricky code so a contributor can follow it

The technique is to write the docstring and comments the way you would
give a talk to an audience with mixed experience: start from the
problem, build up step by step, include small diagrams, and explain what
the code alone cannot show.

## Applies to

Use this skill for a module or function under `factcheck/` whose
mechanism is the hard part: a capable reader cannot follow it from the code alone, and the
open questions are why it is built this way and what breaks if it
changes. Use it when asked directly ("explain this like a talk", "make
these comments clearer for someone new"), or offer it when rewritten
comments keep being reported as still confusing.

Use something else for:

| request | what to do |
|---|---|
| an ordinary function | a one-line docstring; this skill is not needed |
| README or AGENTS.md prose | skill `trim-docs` to tighten it, skill `docs-audit` to check it |
| a comment that your own change made out of date | fix it in that change (skill `boyscouting`) |

A talk-style docstring is several times longer than a plain one. Use it
only where the mechanism needs it, and say so when offering it, because
the user decides whether it is worth the length.

## Worked examples in this repository

- `factcheck/mdcore/fences.py`, module docstring: what the module is
  (the single definition of "inside a fenced code block"), the problem
  it replaced (each of the earlier scripts had its own fence rules), and
  then CommonMark's rules as a short list a reader can compare with
  `OPEN` and `CLOSE`.
- `factcheck/mdcore/slugs.py` (`github_slug`): the rule, a real example
  confirmed against a rendered page, why `seen` must see every heading in
  document order, and a "Known gap" paragraph naming an input it handles
  incorrectly.

## The structure

Write these parts in this order, as paragraphs of the module docstring
or as a comment block above the function. Leave out parts the subject
doesn't need, but don't reorder them. Start each part by saying what it
covers ("where the `-1` counters come from"), never with a judgment
("the clever part"): an evaluative label influences how the next reader,
including an agent, weighs the code below it.

1. **What this file is, in one line.** The first line of the docstring
   says it, as in `fences.py`.
2. **The problem: what first, then why.** Say what the code does, then
   describe the obvious alternative and how it fails ("each check
   detects fences its own way, and they disagree about when a fence
   closes").
3. **Background the mechanism depends on, and nothing more.** Context
   from outside the file (CommonMark's fence rules, GitHub's slug
   algorithm), with one real input. Not a tutorial on the specification.
4. **The rule, stated once, then a diagram.** One sentence that can be
   repeated, a small worked input annotated with what happens to each
   line, then the consequences as a short list.
5. **The core mechanism**, introduced by starting from what a reader is
   likely to guess first ("a fence closes at the next line of backticks.
   It doesn't: ...").
6. **Reasons the code can't show, placed at the lines they apply to**:
   a renderer's behaviour, or a caller that relies on line numbers not
   changing. Explain what depends on what, rather than collecting the
   points into a "don't change" list.
7. **Pitfalls and known gaps.** What fails without any error, and what
   (if anything) detects it.
8. **How to change it safely.** Name the test module that covers the
   behaviour (`tests/test_mdcore.py` for `mdcore`, otherwise the check's
   own test module) and the test case to add first.

Comments on individual functions use the same voice and stay short: what
this piece does in terms of the sections above, and, where relevant, why
the obvious approach wasn't used on that line. Use a separate section
only when several lines share one cause that the header explains. If an
explanation mainly defends code that is dead, delete the code instead of
explaining it.

## Voice

- Define every term in words the first time you use it.
- Use real inputs from this repository (a heading in `README.md`, a
  fence from a skill) rather than `foo`; a reader can check a real one.
- Start from what the reader would expect, then explain why it doesn't
  work.
- Keep the name a reader would search for next to the plain-language
  description (`scan_lines`, "the line scanner").
- Leave history out of the body, apart from one dated line.
- Say what a check enforces, not which inputs got past an older version
  (AGENTS.md, "Public text").

## Diagrams

Use a diagram wherever the explanation would otherwise begin "imagine a
document containing...". Write it as plain text inside the docstring,
within the file's existing line width, with an input on the left and
what happens to it on the right.

```
    ````md        open  (backtick, 4)
    ```sh         body  -- 3 < 4, so not a closer
    ```           body
    ````          close
```

Other shapes that work:

- **Trees**: a directory tree as `tree` prints it, with each node
  annotated in a right-hand column.
- **Decisions**: a small table of input, branch and result, one row per
  case.
- **Code shapes**: one dotted name or attribute path per line, each with
  a short note on what it is.

Keep each diagram small enough to check by hand, because every line of
it is a claim.

## Check every claim before committing

A talk-style docstring makes many claims that sound authoritative.
Before committing:

- **Search for every "always", "never", "every" and "only".** "Checks
  that care about fences go through this module" is a claim about other
  files, so grep `factcheck/` for fence markers and read each match. (One
  such search matches `skillfiles.py`; reading it shows that the test
  there runs on a line `scan_lines` has already classified as an opening
  fence, so the claim holds.) A search that finds nothing proves nothing
  until you have seen the same search find something (nixos-configs
  §22).
- **Run the code on the diagram's input.** Pass the diagram's input to
  the function (`python3 -c` with `scan_lines`, or `github_slug` with a
  fresh `seen`) and compare its output with the diagram line by line.
- **Read the tool's source before writing "X catches Y".** A check that
  never fires on that case prevents nothing (nixos-configs §28).
- **Count anything you state as a number**, or leave the number out
  (skill `fact-hygiene`).

Then run `scripts/check`, and name the rung you reached. A docstring is
verified by reading and running the code it describes, which no test
does for you.

## See also

- `fact-hygiene`, `trim-docs`, `boyscouting`.
- Adapted from nixos-configs' `explain-tricky-code` skill, whose worked
  example was a Nix module; this version uses `mdcore` instead.

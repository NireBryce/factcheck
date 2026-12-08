---
name: explain-tricky-code
description: Writes comments for a module or function whose design isn't obvious, covering what it does, why it's shaped that way, and what breaks if it changes.
when_to_use: Asked to explain code like a talk, make comments clearer for newcomers, or redo a comment rewrite that is still confusing.
---

# Explaining tricky code so a contributor can follow it

Technique: write the docstring and comments like a talk to a mixed-skill
audience. Start from the problem, build up, add small diagrams, and
explain what the code alone does not show.

## Applies to

A module or function under `factcheck/` whose mechanism is the hard
part: a competent reader cannot follow it from the code alone, and the
open questions are why it is shaped this way and what breaks if it
changes. Use it when asked directly ("explain this like a talk", "make
these comments clearer for someone new"), or offer it when a comment
rewrite keeps coming back "still confusing".

Not this skill:

| ask | what to do |
|---|---|
| an ordinary function | a one-line docstring; nothing here |
| README or AGENTS.md prose | skill `trim-docs` to tighten it, skill `docs-audit` to check it |
| a comment your own change made stale | fix it in that change (skill `boyscouting`) |

A talk-style docstring is several times longer than a plain one. Use it
only where the mechanism needs it, and say so when offering it, because
the user decides.

## Worked examples in this repo

- `factcheck/mdcore/fences.py`, module docstring: what the module is
  (one definition of "inside a fenced code block"), the problem it
  replaced (the ancestor's scripts each carried their own fence rules),
  then CommonMark's rules as a short list a reader can check against
  `OPEN` and `CLOSE`.
- `factcheck/mdcore/slugs.py` (`github_slug`): the rule, a real example
  confirmed against a rendered page, why `seen` must see every heading in
  document order, and a "Known gap" paragraph naming the input it gets
  wrong.

## The shape

Write the parts in this order, as paragraphs of the module docstring (or
a comment block above the function). Skip parts the subject does not
need; do not reorder them. Lead each with what it describes ("where the
`-1` counters come from"), never a judgment ("the clever part"): an
evaluative label biases how the next reader, an agent included, weighs
the code beneath.

1. **What this file is, in one line.** The first docstring line says it,
   as `fences.py`'s does.
2. **The problem: what first, why second.** State what the code does,
   then the obvious alternative and how it fails ("each check detects
   fences its own way, and they disagree on when a fence closes").
3. **Background the mechanism needs, and only that.** Context from
   outside the file (CommonMark's fence rules, GitHub's slugger), with
   one real input. Not a tutorial on the spec.
4. **The rule once, then a diagram.** One repeatable sentence, a small
   worked input annotated with what happens to each line, then the
   consequences as a short list.
5. **The core mechanism**, introduced from the reader's likely first
   guess ("a fence closes at the next line of backticks. It doesn't:
   ...").
6. **Reasons the code cannot show, at the line they concern**: a
   renderer behaviour, a caller that depends on line numbers staying
   put. Explain what depends on what; don't gather them into a "don't
   change" list.
7. **Traps and known gaps.** What fails silently, and what (if anything)
   catches it.
8. **How to change it safely.** The test module that pins the behaviour
   (`tests/test_mdcore.py` for `mdcore`; a check's own test module
   otherwise) and the case to add to it first.

Per-function comments use the same voice and stay short: what the piece
does in terms of the sections above, plus any "why not the obvious
thing" for that line.

## Voice

- Define every term at first use, in words.
- Use real inputs from this repo (a heading in `README.md`, a fence from
  a skill), not `foo`; a reader can check a real one.
- Start from what the reader would expect, then say why it doesn't work.
- Keep the greppable name next to the plain word (`scan_lines`, "the
  line scanner").
- Keep history out of the body beyond one dated line.
- Say what a check enforces, not which inputs got past an older version
  (AGENTS.md, "Public text").

## Diagrams

Use one wherever the explanation would otherwise start "imagine a
document containing...". Plain text inside the docstring, within the
file's existing line width: an input on the left, what happens on the
right.

```
    ````md        open  (backtick, 4)
    ```sh         body  -- 3 < 4, so not a closer
    ```           body
    ````          close
```

Keep each diagram small enough to check by hand, because every line is a
claim.

## Verify every claim before landing

A talk-style docstring makes many authoritative-sounding claims. Before
committing:

- **Grep every "always", "never", "every" and "only".** "Checks that
  care about fences go through this module" is a claim about other files:
  grep `factcheck/` for fence markers and read each hit. (One such grep
  hits `skillfiles.py`; reading it shows the test runs on a line
  `scan_lines` already classified as an opener, so the claim holds.) A
  zero means nothing until you have seen the grep return a hit
  (nixos-configs §22).
- **Run the code against the diagram.** Feed the diagram's input to the
  function (`python3 -c` with `scan_lines`, or `github_slug` with a fresh
  `seen`) and compare its output line by line.
- **Read the tool's source before writing "X catches Y".** A check that
  never fires on the case prevents nothing (nixos-configs §28).
- **Count anything you quote**, or drop the number (skill
  `fact-hygiene`).

Then run `scripts/check`, and name the rung: a docstring is checked by
reading and running the code it describes, which no test does for you.

## See also

- `fact-hygiene`, `trim-docs`, `boyscouting`.
- Adapted from nixos-configs' `explain-tricky-code` skill, whose worked
  example was a Nix module; this one points at `mdcore` instead.

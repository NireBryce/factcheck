---
name: new-skill
description: Writes a new SKILL.md, or fixes the frontmatter of an existing skill.
when_to_use: Creating a SKILL.md, or editing any skill's description or when_to_use.
---

# Writing a new skill

## Applies to

Use this skill when creating `.agents/skills/<name>/SKILL.md`, or when
editing the `description` or `when_to_use` of an existing skill. Editing only the body of a skill
does not need this skill.

## The rule

A skill's text is split across three places, each seen by different
readers:

| Where | What it holds | Who sees it |
|---|---|---|
| `description` | One sentence saying what the skill does, starting with a verb. No file paths, no parenthetical lists of scope, no trigger conditions. | The skill listing in every harness |
| `when_to_use` (optional) | Short trigger phrases, on one line. | Claude Code only, which appends it to the description |
| `## Applies to` (the first section) | The full list of when to use it, when not to, and exceptions. | Anyone who has loaded the skill |

The listing shows only the frontmatter, and the listing is all a session
sees when it decides whether to load a skill. Other harnesses ignore
`when_to_use`, so nothing important may appear only there. Both values
must be plain YAML scalars: they must not start with a quote (a value
such as `"push", "ship it"` parses as a quoted string followed by junk,
so open with a word instead), and must not contain `: ` or ` #`.

**Write both with the words people use.** Include what a user would type
or an agent would think when the task comes up ("push", "ship it",
"merge this"), not only the skill's own vocabulary. To test it, ask
whether a request phrased without the skill's name would still match.
Take the phrases from `AGENTS.md`, the issue tracker and past sessions,
and don't widen the skill's scope to fit them. Claude Code cuts the
description and `when_to_use` together at a fixed number of characters
(`listing-cap` in the `skill-files` settings), so keep both short.

## Frontmatter keys

Any key in the frontmatter table at https://code.claude.com/docs/en/skills
is allowed, plus `when_to_use`. Claude Code ignores an unknown or
misspelt key without an error, so `skill-files` reports one it does not
know (`allowed-keys` in its settings, which defaults to the documented
keys; read the table for the current list instead of copying it here).

Two things are banned:

- **`allowed-tools`** (listed in `banned-keys` in `.agents/factcheck`):
  it lets a skill run commands without a prompt, and a hook cannot see
  the call.
- **Syntax that runs a command when the skill loads**: an exclamation
  mark immediately before a backtick, or a code fence opened with three
  backticks followed by an exclamation mark. `skill-files` flags it
  anywhere in a `SKILL.md`, so in prose never put an exclamation mark
  immediately before a backtick.

Suggest a key when it fits the skill, and say why in the same message:

| Key | Fits a skill that... |
|---|---|
| `disable-model-invocation: true` | has outward effects (pushes, files issues, hands off work), so only the user starts it |
| `paths` | applies only under certain files |
| `user-invocable: false` | is background knowledge that a user would never type as a command |
| `argument-hint`, `arguments` | takes an argument when typed as a command |
| `effort`, `model` | needs a different effort or model than the session |

`context: fork`, `agent`, `hooks` and `shell` are not banned. A forked
skill starts without the conversation, so fork only a skill whose body
stands alone. A skill's `hooks` exist only after the skill is invoked,
so they cannot replace the hooks in `.agents/settings.json`.

`factcheck skill-files`, which runs as part of the self-check in
`scripts/check`, enforces the mechanical parts of this: the shape of the
description, `when_to_use` on one line, the frontmatter keys, the
command-injection syntax, and the links and mentions inside the skill.
This repository runs factcheck over its own skills, so a skill that
breaks these rules fails CI.

## The shape of the body

After `## Applies to`, a skill that is a procedure has these parts:

- **Why this exists**: what goes wrong without the skill, and what
  skipping each step costs. Date it where there is a date.
- **Before you start**: do the work in a worktree (`use-a-worktree`),
  and name anything else the steps assume.
- **Steps**, numbered. Give the command where there is one and plain
  words where there is not. Add "expect ..." or "if it differs ..." where
  a step is likely to go wrong. When a step is a fixed command sequence
  that recurs, put it in a script under `scripts/` and have the step run
  it, so the commands have one place to change.
- **A verification step** that says which rung you reached (AGENTS.md,
  "Before calling it done").
- **If something fails**: each item gives the symptom and the step to go
  back to.

A heading is for navigation and the text under it is for clarity. Readers
skim without re-reading the heading, so each bullet must make sense
without it (AGENTS.md, "Write plainly").

A skill whose cases are independent lookups, such as a table of traps
and the command for each, needs no steps: write one section per case,
each readable without the others.

## Branches, extra files and compaction

- **Branches.** A skill that branches once, at the start, stays in one
  file. Put a table first where each row tests something observable (a
  command's output, whether a file exists) and names the branch, then
  give each branch its own numbered steps under its own heading, and
  keep the preconditions and final checks that every branch shares in one
  place outside the branches. Choose the row yourself instead of handing
  the choice to a subagent. If the branches have different triggers, they
  are different skills.
- **Extra files next to `SKILL.md`.** Don't add one unless the user asked
  for it. When one would fit, propose it. It fits where one flow is
  needed only some of the time, where the reference material is long and
  only looked up, or where the body would pass the `max-lines` limit of
  `skill-files`. Keep in `SKILL.md` anything that must hold on every run,
  because an extra file is read only when a step points at it and is not
  re-attached after compaction.
- **Compaction.** After the conversation is compacted, Claude Code
  re-attaches only the most recent invocation of each skill, and keeps
  only the start of each one (the limits are in its skills
  documentation). Put what must hold on every run, such as commands and
  never-do rules, at the top of the file. A rule that must hold across a
  whole session belongs in `AGENTS.md`, which is reloaded from disk.

## Steps

1. Choose a kebab-case name, and use the same name for the directory,
   with one `SKILL.md` in it. Discovery is automatic, but a session that
   was already running may not list the new skill until a later turn.
2. Write the description first, on its own. Cover the body and ask
   whether a session deciding to load this skill would understand what
   it is for. If it needs a second clause, that clause belongs in
   `## Applies to` instead.
3. Write `## Applies to` directly after the title: when to use the
   skill, when explicitly not to (a table of "instead use ..." rows
   works well), and any exceptions. Copy any short trigger phrases that
   the description doesn't include into `when_to_use`.
4. Write the body (see "The shape of the body"). Refer to real files and
   commands.
5. Reread the description against the finished body, and update it if
   the body now covers more or less.
6. Compare it with the neighbouring skills. If it is noticeably longer or
   more parenthetical than they are, trim it the same way.
7. Regenerate the skills index with
   `python3 -m factcheck fix-generated wiki/meta/skills-index.md`. The
   `generated` check reports STALE GENERATED until you do, after adding a
   skill or editing any `description` or `when_to_use`.
8. Run `scripts/check`.

## A before and after

Too much scope and trigger text in the sentence:

> Known traps in creating, renaming, or wiring a check, including
> registry pitfalls, config-key shadowing and plugin-API gaps (see
> below).

Better:

> Adds a check to factcheck and registers it.

## See also

- The other skills in `.agents/skills/` serve as worked examples.
- Adapted from nixos-configs' `new-skill` skill. That repository marks
  skills that depend on a guard hook with a `**Needs:**` tag. This
  repository doesn't use the tag, because none of its skills relies on a
  hook in `.agents/hooks/` to be safe to follow.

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
must be plain YAML scalars: they must not start with a quote, and must
not contain `: ` or ` #`.

Only the keys `name`, `description` and `when_to_use` are allowed. Don't
add `allowed-tools`, and don't use any syntax that runs a command when
the skill loads: an exclamation mark immediately before a backtick, or a
code fence opened with three backticks followed by an exclamation mark.
In prose, never put an exclamation mark immediately before a backtick.

`factcheck skill-files`, which runs as part of the self-check in
`scripts/check`, enforces the mechanical parts of this: the shape of the
description, `when_to_use` on one line, the allowed keys, the
command-injection syntax, and the links and mentions inside the skill.
This repository runs factcheck over its own skills, so a skill that
breaks these rules fails CI.

## Steps

1. Choose a kebab-case name, and use the same name for the directory.
   Skills are discovered automatically; there is no list to update.
2. Write the description first, on its own. If it needs a second
   clause, that clause belongs in `## Applies to` instead.
3. Write `## Applies to` directly after the title: when to use the
   skill, when explicitly not to, and any exceptions. Copy any short
   trigger phrases that the description doesn't include into
   `when_to_use`.
4. Write the body in whatever form the task needs, for example the
   reason for the skill, the steps, common mistakes, and related skills.
   Refer to real files and commands.
5. Reread the description against the finished body, and update it if
   the body now covers more.
6. Run `scripts/check`.

## See also

- The other skills in `.agents/skills/` serve as worked examples.
- Adapted from nixos-configs' `new-skill` skill. That repository marks
  skills that depend on a guard hook with a `**Needs:**` tag. This
  repository doesn't use the tag, because none of its skills relies on a
  hook in `.agents/hooks/` to be safe to follow.

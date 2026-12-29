# Skills index

_Last modified: 2026-12-29_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page lists every skill in `.agents/skills/`, with what it does
and when to use it.
A skill is a written procedure for a recurring task, which an agent
loads when the task comes up. The table is generated from each skill's
frontmatter, and the `generated` check fails while it differs from the
skills.

## Contents

- [Quick facts](#quick-facts)
- [How skills are found](#how-skills-are-found)
- [Adding or changing a skill](#adding-or-changing-a-skill)
- [Where the skills came from](#where-the-skills-came-from)

## Quick facts

<!-- generated:skills-index -- from the frontmatter of each .agents/skills/*/SKILL.md, by `factcheck fix-generated`; change the source, not this table -->

| Skill | Does | Use when |
|---|---|---|
| [`boyscouting`](../../.agents/skills/boyscouting/SKILL.md) | Fixes small, local problems in files you're already editing, in the same commit as the main task. | Noticing a stale comment, dead import, unused variable or similar small flaw in a file you're changing for another reason. |
| [`boyscouting-all`](../../.agents/skills/boyscouting-all/SKILL.md) | Sweeps the whole repo for small, local cleanups and lands them as one scoped change. | Asked to "boyscout the repo" or "clean up the small stuff everywhere" as a standalone task, not a fix noticed mid-task. |
| [`docs-audit`](../../.agents/skills/docs-audit/SKILL.md) | Checks the claims in the README, book, AGENTS.md, skills and wiki against the code with read-only subagents, then verifies and applies the corrections. | Asked to audit, fact-check or verify the docs, a section of them, or find stale or wrong docs. |
| [`explain-tricky-code`](../../.agents/skills/explain-tricky-code/SKILL.md) | Writes comments for a module or function whose design isn't obvious, covering what it does, why it's shaped that way, and what breaks if it changes. | Asked to explain code like a talk, make comments clearer for newcomers, or redo a comment rewrite that is still confusing. |
| [`fact-hygiene`](../../.agents/skills/fact-hygiene/SKILL.md) | Keeps facts, dated status, cross-references and copied counts, versions or config values from going stale when you write them. | Writing a claim about a consumer repo or an external system, a status as of a date, a comment stating something about other code as current fact, or a count, version or config value copied from another file. |
| [`git-archaeology`](../../.agents/skills/git-archaeology/SKILL.md) | Finds the commit that added, changed or removed something when the file has since been renamed or moved. | Asked when something was removed, git log on a file's current path comes back empty, or about to conclude no commit ever touched something. |
| [`handling-contributions`](../../.agents/skills/handling-contributions/SKILL.md) | Reviews a pull request from somebody else, adds the maintainer's own fixes on top of it, and merges it so that the contributor stays the author of their commits. | Somebody else opened a PR, a PR comes from a fork, or the user asks to review, fix up or merge a contributor's PR, to check it for anything malicious, or to give a contributor credit. |
| [`handoff`](../../.agents/skills/handoff/SKILL.md) | Hands work to a fresh session by committing it to a branch and opening a PR whose body is the handoff note. | Asked for a handoff, to end or wrap up the session, or to continue in a fresh session, or after a task finishes and the next one is unrelated. |
| [`investigate-bug`](../../.agents/skills/investigate-bug/SKILL.md) | Checks whether a reported bug or symptom is already a tracked thread before you investigate it. | Someone reports a false finding, a missed finding, a crash or odd output, before reproducing or diagnosing it. |
| [`new-skill`](../../.agents/skills/new-skill/SKILL.md) | Writes a new SKILL.md, or fixes the frontmatter of an existing skill. | Creating a SKILL.md, or editing any skill's description or when_to_use. |
| [`new-wiki-page`](../../.agents/skills/new-wiki-page/SKILL.md) | Creates a wiki page with the date line, Contents block, sibling decision and index entry the self-check requires. | Creating any new page under wiki, such as a topic page, a how-to or a new index. |
| [`plain-prose`](../../.agents/skills/plain-prose/SKILL.md) | Rewrites mannered or indirect sentences in docs, skills and comments so a reader gets the point on first read, without changing what they say. | Asked to lint prose for mannered, Claude-sounding, indirect or unclear wording, or to make the README, book, wiki or comments plainer. |
| [`port`](../../.agents/skills/port/SKILL.md) | Ports conventions and scaffolding from other repos into this one, adapted to this repo's own vocabulary rather than copied. | A request to adopt, port, extract or sync templates, CI, branch protection, hooks or skills from other repos into this one. |
| [`propose-issue`](../../.agents/skills/propose-issue/SKILL.md) | Proposes a GitHub issue for a real bug in this repo's code or docs that you found while doing something else. | Noticing a defect while working on something unrelated, such as a check that misfires, a README example that fails, or a doc claim the code contradicts. |
| [`review`](../../.agents/skills/review/SKILL.md) | Reviews a change using this repo's own checks and the traps a doc checker falls into. | Reviewing a PR, branch or commit, or before saying your own change is done. |
| [`security-release`](../../.agents/skills/security-release/SKILL.md) | Suggests a release after a security fix, so that the repositories that pin factcheck can get it, and makes the release when the user agrees. | You fixed a security issue here, or a security fix landed and is not released yet, or the user asks for a security release or a point release. |
| [`ship`](../../.agents/skills/ship/SKILL.md) | Lands work on experimental through a branch, a PR, green CI, one combined merge-and-delete question, the merge and the branch deletion, and opens the promotion PR to main. | A bare "push", ship it, land this or merge this, any ask to get changes onto experimental, or an ask to promote experimental to main. |
| [`trim-docs`](../../.agents/skills/trim-docs/SKILL.md) | Tightens README, AGENTS.md and skill prose without breaking what the self-check pins or losing facts that matter. | Asked to tighten, trim or make more concise the README, AGENTS.md or a skill. |
| [`use-a-worktree`](../../.agents/skills/use-a-worktree/SKILL.md) | Sets up an isolated git worktree so work doesn't happen in the shared checkout. | Before any task that will branch, commit, merge or check out, at the first git command that moves a branch or changes what's checked out. |
| [`wiki-concepts`](../../.agents/skills/wiki-concepts/SKILL.md) | Records new concepts on the wiki's recent-concepts page, rotates old ones into the glossary, and runs Haiku passes that check entries and list missing ones. | A change introduces a new term, convention or mechanism, the self-check reports a CONCEPTS finding, or asked whether the concepts pages are still relevant or complete. |
| [`wiki-history-sweep`](../../.agents/skills/wiki-history-sweep/SKILL.md) | Moves a wiki page's resolved-incident narrative into a history companion page, and finds the pages that need it. | A wiki page carries narrative about fully resolved problems, or running the history candidates sweep. |
| [`wiki-sync`](../../.agents/skills/wiki-sync/SKILL.md) | Checks whether your change left a wiki page stale, or a skill and the wiki section that retells it out of step, and fixes it in the same change. | At the end of any change that could make something the wiki states no longer true, after editing a skill, or when the self-check reports STALE RETELLING. |

<!-- /generated -->

## How skills are found

Each skill is a plain markdown file at `.agents/skills/<name>/SKILL.md`.
Claude Code reads them through the `.claude/skills` symlink and lists
each one by its `description` and `when_to_use` frontmatter; other
agent harnesses, and people, can read the files directly. Skills are
not grouped into category folders: each skill's folder sits directly
under `.agents/skills/`. Skills that share a prefix (`wiki-*`) sort
together, and that is the only grouping.

## Adding or changing a skill

Skill `new-skill` explains how to write the frontmatter. The
`skill-files` check validates the skill files, and the `skills` check
reports a doc that names a skill that does not exist. When the
frontmatter changes, regenerate this table with
`python3 -m factcheck fix-generated wiki/meta/skills-index.md`.

## Where the skills came from

`ship`, `use-a-worktree`, `review`, `fact-hygiene`, `new-skill`,
`boyscouting`, `boyscouting-all`, `git-archaeology`, `propose-issue`,
`investigate-bug`, `handoff`, `trim-docs` and `explain-tricky-code` are
adapted from the skills of the same names in
[nixos-configs](https://github.com/NireBryce/nixos-configs), as are the
wiki skills `new-wiki-page`, `wiki-sync`, `wiki-concepts` and
`wiki-history-sweep`. `docs-audit` combines that repository's
`docs-audit-all` and `wiki-fact-check`. `plain-prose` is adapted from the
skill of that name in dirs-as-categories, another of the user's
repositories, with nixos-configs' writing rules added. `security-release`
is adapted from the skill of that name in
[helen](https://github.com/NireBryce/helen), the user's repository of
shared skills. `handling-contributions` was written for both repositories
at the same time.

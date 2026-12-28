# Contributing

Contributions are welcome from people and from coding agents, and the same
rules apply to both.

- [Working in this repo](wiki/internals/working-in-this-repo.md) gives the
  steps: setting up a clone, making a change, opening a PR and reporting a
  bug.
- [`AGENTS.md`](AGENTS.md) has the rules behind those steps. Coding agents
  start there.

Every change reaches `experimental`, the default branch, through a PR. Run
`scripts/check` before you push, because CI runs the same script.

## Turn off your agent's built-in memory

Turn off the built-in memory of your coding agent while you work here,
because its notes reach nobody else and can contradict this repository's
files.

In Claude Code, put this in `.claude/settings.local.json`, which this <!-- path-ok: each contributor creates this file, and git ignores it -->
repository's `.gitignore` lists:

```json
{ "autoMemoryEnabled": false }
```

In another program, look for its own setting. As of 2026-12-28 the
repository does not turn the memory off for you.

When you or your agent learn something that the next session needs, commit
it. [How this repository remembers things](wiki/internals/memory.md) says
which file it goes in, and gives the reasons for this rule.

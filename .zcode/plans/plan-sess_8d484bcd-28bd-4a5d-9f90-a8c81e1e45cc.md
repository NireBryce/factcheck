# Do issues #20, #21, #22 — three sequential PRs, parity-run against nixos-configs

## Context

Three open feature issues remain after the bug round. Decisions you made: finish decoupling #20 (no new memory-system checker), config at `.agents/factcheck` with back-compat (#21), full #22 scope (stress suite + pins + filed follow-up issue for the history scanner), landing as three PRs (20 → 21 → 22, each merged before the next starts). The local clone at `/home/elly/projects/nixos/nixos-configs` (branch `experimental`, recently pulled) is the parity instrument, via this repo's `examples/nixos-configs.toml` + `examples/nixos-plugins/` harness — read-only `--root` runs only, no edits to that clone. Work in worktrees under /tmp; commits unsigned (signing agent broken in this env, matching recent history); `Co-Authored-By: Claude` trailer.

---

## PR 1 — `fix/20-lessons-decouple` (Fixes #20)

**Reality:** `lessons-index` is already a generalized core check (opt-in via `[lessons] page`). What's still origin-specific are defaults from nixos-configs, and the clone renamed its tree (`wiki/agent-lessons-learned*` → `wiki/lessons-learned*`), leaving stale paths.

1. **Strip origin-specific defaults from core** (per AGENTS.md "defaults are one repo's conventions"):
   - `r'^wiki/agent-lessons-learned(\.md|/)'` from `DEFAULT_EXEMPT` in `factcheck/checks/contents.py:41-44`; the same regex in `factcheck/checks/siblings.py:43`; and `r'^wiki/agent-lessons-learned'` in `factcheck/checks/docrefs.py:115`.
   - The `0-human-README.md` default exempt in `factcheck/checks/lessons.py:57` → default becomes empty (live clone has no `0-` file; verified).
   - **Left alone deliberately:** `-for-agents.md$` (factcheck's own generic sibling convention) and `-history.md$` (adjacent leak, but out of #20's scope — mentioned in the PR as a proposed follow-up, not fixed).
2. **Move the removed exempts + rename fixes into `examples/nixos-configs.toml`**: add the `agent-lessons-learned` exempts to its `[contents]`/`[docrefs]` sections; update `[lessons] page/dir` to `wiki/lessons-learned.md` / `wiki/lessons-learned`; drop the dead `disabled = ["lessons"]` entry (the check is now named `lessons-index` and the example wants it on).
3. **Tests (same commits as the default changes)**: fixture tests pinning the new defaults (e.g. a page under `wiki/agent-lessons-learned/` now yields contents/docrefs findings unless the consumer configures exempts; lessons dir without the 0-file passes with no exempt config); update the env-gated parity path in `tests/test_lessons.py:140` to `wiki/lessons-learned.md`.
4. **README**: no claims go stale (the checks table already says lessons-index is opt-in); verify with grep before done.
5. **Parity rung**: baseline `factcheck check --root <clone> --config examples/nixos-configs.toml` on current `main`, then the branch; diff findings — only intended deltas allowed.

## PR 2 — `feat/21-config` (Fixes #21)

1. **Config discovery** (`factcheck/config.py`): `--config` > `<root>/.agents/factcheck` > legacy `<root>/factcheck.toml` (both honored indefinitely; consumers pin by revision). This repo migrates: `git mv factcheck.toml .agents/factcheck`.
2. **Config language recorded**: stays TOML — stdlib `tomllib` only, hand-editable with comments; YAML/JSON would need a dep or lose comments. Documented in README + `config.py` docstring (the issue asked to "look into and decide").
3. **Path excludes**: `[scopes] exclude = [...]` (all scopes) and per-scope `<name>-exclude = [...]`. Implementation: unify scope matching on `globs.glob_regex` (`factcheck/globs.py` — "one definition, deliberately") — enumerate candidate files once preserving the walker rules (no symlinks, no `.git`), match repo-relative posix paths against include + exclude patterns. `DEFAULT_SCOPE = ['**/*.md']` semantics are identical under `glob_regex` (verified: `**/` matches zero+ dirs).
4. **Strict `[checks] disabled` validation**: unknown name → exit 2 naming it (same strictness as `--skip`, `cli.py:93-95`), validated after plugins load so plugin-registered checks are legal names. `examples/nixos-configs.toml`'s dead entry is already gone in PR 1.
5. **Plugins enable/disable**: already fully config-driven via `[plugins] load` — documented as such, nothing added.
6. **Tests**: discovery order (new file, legacy fallback, `--config` override), excludes (per-scope, global, interaction with dedupe/symlink/.git rules), strict disabled, `**/*.md` default unchanged. Self-check green with the migrated config.
7. **Parity rung**: full run against the clone; findings identical to PR 1's post state (this is where the glob unification gets validated against real, varied scopes).

## PR 3 — `feat/22-pins-and-stress` (Fixes #22)

1. **Pins — prose-region pinning** (new `factcheck/checks/pins.py` + engine):
   - Config `[[pins]]`: `id` (unique), `file` (repo-relative path), exactly one selector — `line` (1-based) | `start`+`end` (literal substring per line; start = first match, end = first match after it, both inclusive) | `heading` (+ optional `level`) resolving the heading's span (heading line → line before next heading of ≤ level, or EOF); optional `contains` sanity substring = the drift tripwire.
   - `pins` check (vacuous when no pins): hard findings — `UNRESOLVED PIN`, `AMBIGUOUS PIN` (no/many matches, duplicate ids, duplicate headings without `level`), `DRIFTED PIN` (`contains` missing), `UNKNOWN PIN FILE`.
   - CLI (flat, alongside fixer commands in `cli.py`): `factcheck pin-gen <file> --id N (--line N | --start S [--end E] | --heading NAME [--level N]) [--contains T] [--write]` prints (or appends) the `[[pins]]` TOML block; `factcheck pin-show [ID]` prints resolved `file:lo-hi` spans + preview for external tooling.
2. **Mutation stress suite** (`tests/test_stress.py`, stdlib `random.Random`, seeded → deterministic): a corpus doc exercising every core check's trigger shapes; each mutation operator (recipe rename, broken link/anchor, heading rename, deleted Contents entry, lesson article delete, date tamper, conflict-marker insert, generated-region edit, count-claim change, …) asserts: unmutated corpus → 0 findings; single mutation applied → ≥1 finding with the expected tag. Several seeds per operator, run under `scripts/check`. Tests-in-lieu-of note goes in the module docstring (no property-testing dep exists; this is the stdlib-only codification).
3. **Follow-up issue** filed in `NireBryce/factcheck` for the git-history drift scanner (the issue explicitly authorizes deferring it), cross-linked from the PR body and a comment on #22.
4. **README**: new pins section + checks-table row — then `factcheck fix-generated README.md` (the table is plugin-rendered from the registry) in the same change.
5. **Parity + exercise**: pin real prose in the clone (by heading and by start/end patterns), `pin-show` the resolutions, full `factcheck check` diffed against the PR 2 post state.

---

## Verification (every PR)

- Each commit green on its own: `scripts/check` in throwaway detached worktrees (ship skill).
- Self-check after config migration (PR 2) — factcheck's own docs must stay clean under `.agents/factcheck`.
- Parity: before/after finding diffs on the clone; any consumer-side gap (e.g. config entries the consumer now needs) is **reported to you**, never edited into their clone.
- Ship each PR per the `ship` skill: push via `gh` credential helper (SSH broken), CI green, one combined merge+delete ask per PR; next branch rebased on updated `main` (fetch over HTTPS).
- Rungs reported honestly per PR: tests pass + self-check + parity-on-consumer (not "used" — that's the consumer's CI pinning the new revision).

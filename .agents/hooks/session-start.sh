#!/usr/bin/env bash
# SessionStart hook (Claude Code). Before the first tool call, it adds to
# the agent's context the repo state that AGENTS.md asks an agent to check:
# the branch, whether this is a linked worktree, the count of dirty paths,
# how far a local experimental or main is behind its last-fetched origin
# copy, and `git worktree list`. When core.hooksPath is unset, it sets it
# to .githooks for this repo, as AGENTS.md "Commands" describes. When
# core.hooksPath has another value, it reports the value and leaves it. It
# also reports a missing jq, because the guard hooks in this directory
# can't read their input without it.
#
# It always exits 0: there is no `set -e`, and every git call is guarded.
# It does not use the network, so the behind count compares with the last
# fetch. It prints plain text, which SessionStart adds to the agent's
# context.
#
# Adapted from nixos-configs' .agents/hooks/session-start.sh.
set -uo pipefail
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

command -v jq >/dev/null 2>&1 \
    || echo "jq not on PATH: guard hooks unarmed (git-guard and untrusted-output can't read their input)"

root="${CLAUDE_PROJECT_DIR:-$PWD}"
root=$(git -C "$root" rev-parse --show-toplevel 2>/dev/null) || exit 0

branch=$(git -C "$root" branch --show-current 2>/dev/null)
echo "branch: ${branch:-(detached at $(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo '?'))}"

# Compared as physical absolute paths, so the verdict doesn't depend on
# git printing both dirs in the same spelling (relative or absolute,
# through a symlink or not).
gitdir=$(git -C "$root" rev-parse --absolute-git-dir 2>/dev/null)
gitdir=$( [ -n "$gitdir" ] && cd "$gitdir" 2>/dev/null && pwd -P)
common=$(cd "$root" 2>/dev/null && cd "$(git rev-parse --git-common-dir 2>/dev/null)" 2>/dev/null && pwd -P)
if [ -n "$gitdir" ] && [ -n "$common" ] && [ "$gitdir" != "$common" ]; then
    echo "checkout: linked worktree ($root)"
else
    echo "checkout: shared checkout ($root) -- work that branches or commits goes in a worktree (skill use-a-worktree)"
fi

dirty=$(git -C "$root" --no-optional-locks status --porcelain 2>/dev/null | wc -l | tr -d ' ')
echo "dirty paths: $dirty"

# Report this only on experimental or main, because a feature branch is
# expected to be behind them.
if { [ "$branch" = experimental ] || [ "$branch" = main ]; } \
    && behind=$(git -C "$root" --no-optional-locks rev-list --count "HEAD..origin/$branch" 2>/dev/null) \
    && [ "${behind:-0}" -gt 0 ] 2>/dev/null; then
    echo "behind origin/$branch: $behind commit(s) as of the last fetch -- fetch before trusting this checkout"
fi

hooks=$(git -C "$root" config --get core.hooksPath 2>/dev/null)
if [ -z "$hooks" ]; then
    if git -C "$root" config core.hooksPath .githooks 2>/dev/null; then
        echo "core.hooksPath: was unset, now .githooks (commit-msg, pre-commit, pre-push)"
    else
        echo "core.hooksPath: unset, and setting it failed -- run: git config core.hooksPath .githooks"
    fi
elif [ "$hooks" != ".githooks" ]; then
    echo "core.hooksPath: $hooks (not .githooks; left alone, so this repo's hooks don't run)"
fi

echo "worktrees:"
git -C "$root" worktree list 2>/dev/null | sed 's/^/  /'
exit 0

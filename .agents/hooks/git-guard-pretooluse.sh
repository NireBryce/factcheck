#!/usr/bin/env bash
# PreToolUse hook (Bash matcher). It stops git commands that discard
# commits, working-tree changes, stashes or branches and are hard to undo,
# and commands that make commits on this repo's `experimental` or `main`.
# It backs up an agent's own check before a step that is hard to reverse;
# it does not replace that check.
#
# Three kinds of verdict:
#
# 1. STATE-CHECKED -- `reset --hard`, `checkout .`/`checkout -- .`,
#    `clean -f`, a forced `checkout`/`switch` (-f, --discard-changes),
#    `checkout [<tree-ish>] [--] <paths>` (two or more words, a `--`, a
#    path-only flag like --ours, or a lone word that doesn't resolve as a
#    commit in the target repo), and `rm -f` without --cached. Each op is
#    recognised in git's subcommand position, not as a word anywhere in the
#    segment. What these destroy is what `git status --porcelain` lists, so
#    the hook runs it in the repo the command targets and decides on the
#    answer, not the string. The path forms check only their named
#    pathspecs when those are plain words (the whole tree otherwise), so
#    discarding one file isn't blocked by an unrelated dirty one.
#    --pathspec-from-file (either spelling) makes the target the whole tree,
#    and its value is never read as a pathspec or tree-ish. Checking out of
#    a tree-ish also counts untracked and ignored files that tree-ish would
#    overwrite:
#    clean tree -> allow, with no message (nothing to lose; this is the
#    ship skill's `reset --hard origin/experimental` recovery after
#    `git branch <b>`); dirty tree -> DENY, listing the dirty paths and
#    telling the model to ask the user. It denies rather than asks, because
#    under --permission-mode auto an ask does nothing and shows no message,
#    while a deny reaches the model in every mode. `clean` counts untracked
#    files (plus ignored ones under -x/-X), the others count tracked
#    changes only (-uno), since that's what each removes. Which repo: the
#    payload's .cwd, moved by any literal `cd <dir>` segment before the git
#    one, then by `git -C <dir>`. A dir that can't be resolved statically
#    (`cd "$W"`, `cd -`), or a status that fails, gets an ask, because an
#    unknown tree may be dirty. The status runs with
#    GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE cleared, -c core.fsmonitor=false
#    (every git call the hook makes does: the check runs no program the
#    repo's config names) and --no-optional-locks: an inherited GIT_DIR
#    points git at another repository with no message,
#    and a read-only check must not take the index lock. The command itself
#    still inherits them, so when any is set in the hook's environment a
#    clean verdict is unverified -> ask.
#
# 2. MOVING A PROTECTED BRANCH -- `commit`, `merge` (not --ff-only,
#    --squash or --no-commit), `cherry-pick`, `revert` and `am` (not
#    -n/--no-commit, and not --abort/--quit/--skip) in a repo whose branch is
#    `experimental` or `main` and which is this repo (the same git common dir
#    as $CLAUDE_PROJECT_DIR, or the checkout this script lives in) -> DENY.
#    AGENTS.md: `experimental` moves only by PR, and `main` only by a
#    promotion PR from `experimental`. `pull` and `merge --ff-only` are left
#    alone: fast-forwarding a local branch to its origin copy is routine.
#    Other repos are left alone too.
#    The command line is tokenized with quotes respected, so only a git at
#    command position counts (after assignments, `command`, `env`, `sudo`
#    and git's global options), never "git commit" inside quoted text. The
#    segments are walked in order: `cd`, `git -C` and subshells move the
#    directory, and `switch [-c|-C] X` / `checkout [-b|-B] X` set the branch
#    the later segments see, so `git switch -c feat/x && git commit` passes
#    and `git switch main && git commit` denies. A branch change the guard
#    can't follow (`switch -`, `switch "$B"`, `gh pr checkout`), or a repo
#    named by --git-dir/--work-tree or a GIT_* variable -> ask. A directory
#    that can't be resolved statically (`cd "$W"`) is not gated: the guard
#    can't tell whether it is this repo. Not gated either: commits in the
#    shared checkout on another branch, which AGENTS.md allows when the
#    user says so and which a hook can't tell apart.
#
# 3. ASK + systemMessage -- force push, push --delete/:ref, push --mirror,
#    branch -D (or -d with -f), filter-branch/filter-repo, stash drop/clear,
#    restore onto the worktree (or from --pathspec-from-file), read-tree -u,
#    worktree remove --force, and `checkout -B`/`switch -C`/`branch -f`/a
#    forced `branch -M|-C` when the target branch already exists (or its
#    repo can't be read). Each has a normal use (ship's
#    post-merge `push --delete`, the `worktree remove --force` in ship
#    step 1's manual loop)
#    and no status that settles it, so they stay "ask". The hook gives the
#    reason twice: in systemMessage, which the user sees in every
#    permission mode, and in additionalContext, which the model sees.
#
# A deny outranks an ask when one command line trips both.
#
# Not gated: `stash` push/save (-u/-a included) -- it moves work into a stash
# rather than dropping it, and the drop/clear that would lose it asks.
# `checkout <one word>` when the word resolves as a commit in the target
# repo -- a branch switch carries local changes or refuses.
#
# Known limits: the hook matches patterns in the command string and does
# not parse git's options. For the state-checked ops, a command that is not
# plain cd and git segments gets an ask, because the hook can't tell which
# repo it acts on (see the whitelist comment below). The patterns for the
# asks see git in a variable (`$g push -f`) but not behind an alias, and can
# miss an unusual cluster of options. When you find a form they miss, add it to the
# patterns. Fixture tests: tests/test_hooks.py and
# tests/test_hooks_git_guard_*.py.
#
# Adapted from nixos-configs' .agents/hooks/git-guard-pretooluse.sh.
set -euo pipefail

# Without jq the hook can't read its input, so say so, in JSON built by
# hand, instead of allowing the command with no message.
if ! command -v jq >/dev/null 2>&1; then
    cat >/dev/null
    printf '%s\n' '{"systemMessage":"git-guard: jq not on PATH, so this Bash command was NOT checked for destructive git actions. Install jq to re-arm the guard."}'
    exit 0
fi

input=$(cat)
command=$(jq -r '.tool_input.command // empty' <<<"$input")
cwd=$(jq -r '.cwd // empty' <<<"$input")
[ -n "$cwd" ] || cwd="${CLAUDE_PROJECT_DIR:-$PWD}"

# Leave out the here-documents that nothing runs, such as a commit message
# (heredoc_text.py says which). When it fails, the guard reads all of the text.
if [[ $command == *'<<'* ]]; then
    if text=$(python3 -I "$(dirname "${BASH_SOURCE[0]}")/heredoc_text.py" <<<"$command" 2>/dev/null) \
        && [ -n "$text" ]; then
        command=$text
    fi
fi


# A short-option cluster or long flag carrying -f/--force (e.g. -f, -uf,
# -fd, --force), but not the safe long forms that refuse to overwrite work
# they haven't seen.
force_flag_re='(^|[[:space:]])-[a-zA-Z]*f[a-zA-Z]*([[:space:]]|$)|(^|[[:space:]])--force([[:space:]]|$)'
safe_force_re='--force-with-lease|--force-if-includes'

# --- Tier 1: state-checked ----------------------------------------------

# resolve_dir <path-word> <base>: print an absolute dir, or nothing when it
# can't be known without running the shell (variables, substitutions, `-`).
resolve_dir() {
    local p=$1 base=$2
    p=${p%\"}; p=${p#\"}; p=${p%\'}; p=${p#\'}
    case "$p" in
        ''|-|*'$'*|*'`'*) return 0 ;;
        '~') p=$HOME ;;
        '~/'*) p=$HOME/${p#\~/} ;;
    esac
    case "$p" in
        /*) printf '%s\n' "$p" ;;
        *) [ -n "$base" ] && printf '%s\n' "$base/$p" ;;
    esac
    return 0
}

# sub_args <text> <subcommand>: for each `git [global opts] <subcommand>` in
# <text>, print the words after the subcommand up to the next shell
# separator, one invocation per line. The subcommand must sit in git's
# subcommand position, so a commit message mentioning it doesn't count.
sub_args() {
    local line i
    local -a w
    while IFS= read -r line; do
        read -ra w <<<"$line"
        for i in "${!w[@]}"; do
            if [ "${w[$i]}" = "$2" ]; then
                printf '%s\n' "${w[*]:i+1}"
                break
            fi
        done
    done < <(grep -oE "(^|[^[:alnum:]_-])git(([[:space:]]+-[Cc][[:space:]]+[^[:space:]]+)|([[:space:]]+-[^[:space:]]+))*[[:space:]]+$2([[:space:]][^;&|()<>]*)?" <<<"$1" || true)
}

co_first=""; co_paths=(); co_whole=0; co_single=0; rm_paths=()

# parse_checkout <args>: succeed when `git checkout <args>` may write paths
# into the worktree (`checkout [<tree-ish>] [--] <paths>`), setting
#   co_first  -- a word that is the tree-ish if it resolves as one (else a path)
#   co_paths  -- the remaining pathspecs (empty: unknown, check the whole tree)
#   co_whole  -- 1 when --pathspec-from-file names the paths: the whole tree
#                is the target, and the option's value is neither a pathspec
#                nor a tree-ish
#   co_single -- 1 for a lone word with no `--`: a branch switch when it
#                resolves as a commit, a path discard otherwise (the caller
#                decides, in the target repo)
# -b/-B/--orphan take a start point, never paths.
parse_checkout() {
    local t dd=0 pathopt=0 skip=0
    local -a w pos=() after=()
    read -ra w <<<"$1"
    co_first=""; co_paths=(); co_whole=0; co_single=0
    for t in "${w[@]}"; do
        if [ "$skip" = 1 ]; then skip=0; continue; fi
        if [ "$dd" = 1 ]; then after+=("$t"); continue; fi
        case "$t" in
            --) dd=1 ;;
            -b|-B|--orphan|--orphan=*|-[a-zA-Z]*[bB]) return 1 ;;
            --pathspec-from-file) co_whole=1; skip=1 ;;
            --pathspec-from-file=*) co_whole=1 ;;
            --ours|--theirs|--conflict=*|-p|--patch) pathopt=1 ;;
            -*) ;;
            *) pos+=("$t") ;;
        esac
    done
    if [ "$co_whole" = 1 ]; then
        co_first=${pos[0]:-}
    elif [ "$dd" = 1 ] && [ "${#after[@]}" -gt 0 ]; then
        co_first=${pos[0]:-}
        co_paths=("${pos[@]:1}" "${after[@]}")
    elif [ "${#pos[@]}" -ge 2 ]; then
        co_first=${pos[0]}
        co_paths=("${pos[@]:1}")
    elif [ "$pathopt" = 1 ]; then
        co_paths=("${pos[@]}")
    elif [ "$dd" = 0 ] && [ "${#pos[@]}" = 1 ]; then
        co_single=1
        co_paths=("${pos[0]}")
    else
        return 1
    fi
    return 0
}

# parse_rm <args>: succeed when `git rm <args>` deletes worktree files it
# would otherwise refuse to (-f, without --cached or a dry run), setting
# rm_paths to the named pathspecs (empty: unknown, check the whole tree --
# always so under --pathspec-from-file, whose value is not a pathspec).
parse_rm() {
    local t dd=0 force=0 whole=0 skip=0
    local -a w
    read -ra w <<<"$1"
    rm_paths=()
    for t in "${w[@]}"; do
        if [ "$skip" = 1 ]; then skip=0; continue; fi
        if [ "$dd" = 1 ]; then rm_paths+=("$t"); continue; fi
        case "$t" in
            --) dd=1 ;;
            --cached|-n|--dry-run) return 1 ;;
            --force) force=1 ;;
            --pathspec-from-file) whole=1; skip=1 ;;
            --pathspec-from-file=*) whole=1 ;;
            --*) ;;
            -*f*) force=1 ;;
            -*) ;;
            *) rm_paths+=("$t") ;;
        esac
    done
    [ "$whole" = 0 ] || rm_paths=()
    [ "$force" = 1 ]
}

# branch_reset <text>: print the branch a command would force onto a new
# commit, if any: `checkout -B <b>`, `switch -C <b>` (--force-create),
# `branch -f <b> [<start>]` (--force), and the target of a forced rename or
# copy, `branch -M|-C [<old>] <new>` (or -m/-c with -f).
branch_reset() {
    local args t prev sub force move skip
    local -a w pos
    for sub in checkout switch; do
        while IFS= read -r args; do
            read -ra w <<<"$args"
            prev=""
            for t in "${w[@]}"; do
                case "$sub:$prev" in
                    checkout:-B|checkout:-[a-zA-Z]*B|switch:-C|switch:-[a-zA-Z]*C|switch:--force-create)
                        printf '%s\n' "$t"; return 0 ;;
                esac
                prev=$t
            done
        done < <(sub_args "$1" "$sub")
    done
    while IFS= read -r args; do
        read -ra w <<<"$args"
        force=0; move=0; skip=0; pos=()
        for t in "${w[@]}"; do
            if [ "$skip" = 1 ]; then skip=0; continue; fi
            case "$t" in
                --force) force=1 ;;
                --move|--copy) move=1 ;;
                -d|--delete) move=2 ;;
                -u|--set-upstream-to|--contains|--no-contains|--merged|--no-merged|--points-at|--sort|--format) skip=1 ;;
                --*) ;;
                -*)
                    case "$t" in *f*) force=1 ;; esac
                    case "$t" in *[MC]*) force=1; move=1 ;; *[mc]*) move=1 ;; esac
                    case "$t" in *[dD]*) move=2 ;; esac
                    ;;
                *) pos+=("$t") ;;
            esac
        done
        if [ "$force" = 1 ] && [ "$move" != 2 ] && [ "${#pos[@]}" -gt 0 ]; then
            if [ "$move" = 1 ]; then
                printf '%s\n' "${pos[${#pos[@]}-1]}"
            else
                printf '%s\n' "${pos[0]}"
            fi
            return 0
        fi
    done < <(sub_args "$1" branch)
}

# without_shell_rm <text>: <text> without each `rm` that is the command
# itself, with its arguments: at the start of a line, or after an unescaped
# ; & | ( or {, or after then, do or else. That one is the shell's rm, which
# has nothing to do with git. An rm after any other word stays, because that
# word can be git under another name (`$g rm -f x`). Lines joined by a
# backslash are joined first, so that `git \` with `rm -f x` on the next line
# stays too. Arguments end at a separator, parenthesis, redirect or backtick,
# so a command substitution in them is still read.
without_shell_rm() {
    local text=${1//\\$'\n'/ }
    sed -E ':again
s/(^|^[;&|({]|[^\][;&|({]|(^|[[:space:];])(then|do|else)[[:space:]])[[:space:]]*rm([[:space:]][^;&|()<>`]*)?($|[;&|()<>`])/\1:\5/
t again' <<<"$text"
}

# classify <segment> [loose]: which tier-1 operation this git segment is, if
# any, keyed on git's subcommand position (sub_args).
#   tracked   -- loses tracked changes (reset --hard, checkout ., forced
#                checkout/switch)
#   untracked -- loses untracked files (clean -f); untracked+ignored with -x
#   paths     -- overwrites named paths (checkout [<tree-ish>] [--] <paths>,
#                or a lone checkout word that may not be a commit)
#   rmpaths   -- deletes named paths even when modified (rm -f)
# With `loose`, a tier-1 verb and its flag anywhere in the text also count
# (as `loose`): that is the whole-command test that decides whether the
# whitelist walk runs, so a git run through a variable or alias is still
# never allowed with no message. The shell's own rm does not count there
# (without_shell_rm). The per-segment state check uses the strict form only.
classify() {
    local seg=$1 a spaced
    while IFS= read -r a; do
        if [[ " $a " =~ [[:space:]]--ha(r|rd)?[[:space:]] ]]; then echo tracked; return; fi
    done < <(sub_args "$seg" reset)
    while IFS= read -r a; do
        if [[ $a =~ ^(--[[:space:]]+)?\.([[:space:]]|$) ]]; then echo tracked; return; fi
    done < <(sub_args "$seg" checkout)
    while IFS= read -r a; do
        if grep -qE -- "$force_flag_re|--discard-changes\b" <<<"$a"; then echo tracked; return; fi
    done < <(sub_args "$seg" checkout; sub_args "$seg" switch)
    while IFS= read -r a; do
        if grep -qE -- "$force_flag_re" <<<"$a"; then
            if grep -qE -- '(^|[[:space:]])-[a-zA-Z]*[xX][a-zA-Z]*([[:space:]]|$)' <<<"$a"; then
                echo ignored
            else
                echo untracked
            fi
            return
        fi
    done < <(sub_args "$seg" clean)
    while IFS= read -r a; do
        if parse_checkout "$a"; then echo paths; return; fi
    done < <(sub_args "$seg" checkout)
    while IFS= read -r a; do
        if parse_rm "$a"; then echo rmpaths; return; fi
    done < <(sub_args "$seg" rm)
    [ "${2:-}" = loose ] || return 0
    seg=$(without_shell_rm "$seg")
    # force_flag_re wants a space after the flag; a separator, parenthesis or
    # quote ends it too.
    spaced=$(tr ';&|()"`'"'" ' ' <<<"$seg")
    if { grep -qE '\breset\b' <<<"$seg" && grep -qE -- '--ha(rd?)?\b' <<<"$seg"; } \
        || grep -qE '\bcheckout\b[[:space:]]+(--[[:space:]]+)?\.([[:space:]]|$)' <<<"$seg" \
        || { grep -qE '\b(checkout|switch|clean|rm)\b' <<<"$seg" \
             && grep -qE -- "$force_flag_re|--discard-changes\b" <<<"$spaced"; }; then
        echo loose
    fi
}

# Skip a command unless it runs git, in any spelling, or has a tier-1 verb,
# which counts even when the word git is not there. A variable in front of a
# verb that tier 3 asks about can be git too (`$g push -f`).
git_word_re='(^|[^[:alnum:]_-])git([[:space:]]|$)'
git_variable_re='\$\{?[A-Za-z_][A-Za-z0-9_]*\}?"?([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+(push|branch|stash|restore|worktree|filter-branch|filter-repo)([[:space:]]|$)'
if ! [[ $command =~ $git_word_re || $command =~ $git_variable_re ]] \
    && [ -z "$(classify "$command" loose)" ]; then
    exit 0
fi

dirty_lines=""    # "in <repo>:" then "  <porcelain line>" per dirty path
count=0
unverified=""     # human-readable why, when a tier-1 op's repo can't be read
dir=$cwd

# A clean tree means nothing if the guard checked the wrong repo. The
# segment walk below follows two ways to change repo: a bare `cd <path>`,
# and a `git -C <path>` right after `git`. The ways it can't follow are too
# many to list, so this is a whitelist: when a tier-1 verb appears
# anywhere, the hook allows the command with no message only if every
# segment (split on && ; newline only) is one of
#     cd <word>
#     git [-C <word>] <subcommand> <word>...
# with <word> free of quotes, $, backticks, globs, redirects and | & ( ) { }.
# Anything else -> ask. A dirty repo that the walk can resolve still gets a
# deny.
plain_word='[A-Za-z0-9_./:@=+,~^%-]+'
plain_cd="^cd[[:space:]]+${plain_word}\$"
plain_git="^git([[:space:]]+-C[[:space:]]+${plain_word})?[[:space:]]+[a-z][a-z-]*([[:space:]]+${plain_word})*\$"
unmodeled=""
tier1=$(classify "$command" loose)
resets=$(branch_reset "$command")
if [ -n "$tier1" ] || [ -n "$resets" ]; then
    while IFS= read -r s; do
        s=$(sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' <<<"$s")
        [ -n "$s" ] || continue
        if ! [[ $s =~ $plain_cd || $s =~ $plain_git ]]; then
            unmodeled="'$s' is outside the plain 'cd <path>' / 'git [-C <path>] <subcommand> <args>' shapes the guard can follow"
            break
        fi
    done < <(awk '{ gsub(/&&|;/, "\n"); print }' <<<"$command")
fi
# The status below runs with these cleared; the command itself inherits
# them, and git then acts on the repo they name, not the one checked.
inherited=""
for v in GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE; do
    if [ -n "${!v:-}" ]; then inherited+="${inherited:+, }$v"; fi
done
inherited_why=""
[ -z "$inherited" ] || inherited_why="runs with $inherited set in its environment, so git acts on the repo that names rather than the one checked"
# Set this before the walk, because a segment outside the whitelist can
# hide the op from the walk. The walk still runs, so a dirty repo it can
# resolve still gets a deny.
unverified=""
[ -z "$tier1" ] || unverified=${unmodeled:-$inherited_why}
# Every git call below runs with the inherited repo-selecting variables
# cleared and core.fsmonitor off, so the check never runs a program the
# repo's config names. status/rev-parse/ls-tree/show-ref run no hooks.
gitq=(env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE git -c core.fsmonitor=false)
branch_why=""     # ask reason for checkout -B / switch -C / branch -f
plain_word_re="^${plain_word}\$"

# --- Moving experimental or main: commit, merge, cherry-pick, revert, am ---
#
# Which repo is "this repo": $CLAUDE_PROJECT_DIR when the harness sets it,
# else the checkout this script lives in; compared by git common dir,
# physical path, so every worktree of it counts and a symlinked or relative
# spelling doesn't hide one.
common_dir() {
    local d
    d=$("${gitq[@]}" -C "$1" rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || return 0
    (cd "$d" 2>/dev/null && pwd -P) || true
}
project=${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
project_common=$(common_dir "$project")

# tokenize <text>: split a command line the way the shell would, enough to
# find the words at command position. Fills TOK with words, quotes removed;
# segments (split on && || ; | & newline) are separated by a $SEP
# element, and a parenthesis by "$SEP(" or "$SEP)" (a subshell: a cd inside
# it doesn't outlast it). A word that held $, a backtick or an unquoted glob is
# prefixed with $DYN: its value isn't known until the shell runs. Quoted
# text is never split, so `grep "git commit"` is one word, not a command.
# Here-document bodies are skipped. It is not a full shell parser.
SEP=$'\x01'
DYN=$'\x02'
t_w=""; t_in=0; t_dyn=0
tok_flush() {
    if [ "$t_in" = 1 ]; then
        if [ "$t_dyn" = 1 ]; then TOK+=("$DYN$t_w"); else TOK+=("$t_w"); fi
    fi
    t_w=""; t_in=0; t_dyn=0
}
tok_sep() { tok_flush; TOK+=("$SEP"); }
tokenize() {
    local LC_ALL=C
    local s=$1 i=0 n=${#1} c d rest part line delim strip
    local -a docs=()
    TOK=(); t_w=""; t_in=0; t_dyn=0
    while [ "$i" -lt "$n" ]; do
        c=${s:i:1}
        case "$c" in
            "'")
                t_in=1; rest=${s:i+1}; part=${rest%%"'"*}
                t_w+=$part; i=$((i + 2 + ${#part})); continue ;;
            '"')
                t_in=1; i=$((i + 1))
                while [ "$i" -lt "$n" ]; do
                    d=${s:i:1}
                    [ "$d" = '"' ] && break
                    if [ "$d" = '\' ]; then i=$((i + 1)); d=${s:i:1}; fi
                    case "$d" in '$'|'`') t_dyn=1 ;; esac
                    t_w+=$d; i=$((i + 1))
                done
                i=$((i + 1)); continue ;;
            '\')
                d=${s:i+1:1}
                if [ "$d" != $'\n' ]; then t_in=1; t_w+=$d; fi
                i=$((i + 2)); continue ;;
            ' '|$'\t') tok_flush ;;
            '#')
                if [ "$t_in" = 0 ]; then
                    rest=${s:i}; part=${rest%%$'\n'*}; i=$((i + ${#part})); continue
                fi
                t_w+=$c ;;
            $'\n')
                tok_sep
                # Skip the bodies of here-documents opened on this line.
                for delim in "${docs[@]}"; do
                    strip=${delim%%:*}; delim=${delim#*:}
                    while [ "$i" -lt "$n" ]; do
                        rest=${s:i+1}; line=${rest%%$'\n'*}
                        i=$((i + 1 + ${#line}))
                        [ "$strip" = 1 ] && line=${line#"${line%%[!$'\t']*}"}
                        [ "$line" = "$delim" ] && break
                    done
                done
                docs=() ;;
            ';') tok_sep ;;
            '('|')') tok_flush; TOK+=("$SEP$c") ;;
            '|')
                if [ "${t_w: -1}" = '>' ]; then t_in=1; t_w+=$c
                else
                    case "${s:i+1:1}" in '|'|'&') i=$((i + 1)) ;; esac
                    tok_sep
                fi ;;
            '&')
                if [ "${t_w: -1}" = '>' ] || [ "${t_w: -1}" = '<' ] || [ "${s:i+1:1}" = '>' ]; then
                    t_in=1; t_w+=$c
                else
                    [ "${s:i+1:1}" = '&' ] && i=$((i + 1))
                    tok_sep
                fi ;;
            '<')
                if [ "${s:i+1:1}" = '<' ] && [ "${s:i+2:1}" != '<' ]; then
                    # Here-document: note its delimiter, quotes removed.
                    tok_flush; i=$((i + 2)); strip=0
                    [ "${s:i:1}" = '-' ] && { strip=1; i=$((i + 1)); }
                    while [ "${s:i:1}" = ' ' ]; do i=$((i + 1)); done
                    rest=${s:i}; part=${rest%%[[:space:];|&<>()]*}
                    i=$((i + ${#part}))
                    part=${part//\'/}; part=${part//\"/}; part=${part//\\/}
                    docs+=("$strip:$part")
                    continue
                fi
                t_in=1; t_w+=$c ;;
            '$'|'`'|'*'|'?'|'[') t_in=1; t_dyn=1; t_w+=$c ;;
            *) t_in=1; t_w+=$c ;;
        esac
        i=$((i + 1))
    done
    tok_flush
}

# main_walk: walk the segments in order, tracking the directory (cd,
# git -C) and, per worktree, the branch each git switch/checkout leaves
# checked out. A commit-making op in this repo sets main_deny when its
# branch is experimental or main, main_ask when the branch or repo can't
# be told.
main_deny=""; main_ask=""
declare -A BR=()      # absolute git dir -> branch, "?" (unknown), or "" (detached)
declare -A GDIR=()    # directory -> absolute git dir ("" when not a repo)

git_dir_of() {
    if [ -z "${GDIR[$1]+x}" ]; then
        GDIR[$1]=$("${gitq[@]}" -C "$1" rev-parse --absolute-git-dir 2>/dev/null || true)
    fi
    printf '%s' "${GDIR[$1]}"
}

# is_dyn <word>: the word's value isn't known statically.
is_dyn() { [ "${1:0:1}" = "$DYN" ]; }

# branch_after <repo dir> <subcommand> <args...>: print the branch a
# switch/checkout leaves checked out -- a name, "" for detached, "?" when
# it can't be told -- or nothing (exit 1) when it doesn't change branch.
branch_after() {
    local dir=$1 sub=$2 a create="" detach=0 dd=0 skip=0
    local -a pos=()
    shift 2
    for a in "$@"; do
        if [ "$skip" = 1 ]; then skip=0; continue; fi
        if [ "$create" = want ]; then create=$a; continue; fi
        if [ "$dd" = 1 ]; then pos+=("--" "$a"); continue; fi
        case "$sub:$a" in
            *:--) dd=1 ;;
            switch:-c|switch:-C|switch:--create|switch:--force-create|checkout:-b|checkout:-B|checkout:--orphan|switch:--orphan)
                create=want ;;
            switch:--create=*|switch:--force-create=*|checkout:--orphan=*|switch:--orphan=*)
                create=${a#*=} ;;
            *:--detach|*:-d) detach=1 ;;
            *:--pathspec-from-file) skip=1 ;;
            *:-) pos+=("$a") ;;
            *:-*) ;;
            *) pos+=("$a") ;;
        esac
    done
    if [ -n "$create" ] && [ "$create" != want ]; then
        is_dyn "$create" && { echo '?'; return 0; }
        printf '%s\n' "$create"; return 0
    fi
    [ "$create" = want ] && { echo '?'; return 0; }
    if [ "$sub" = checkout ] && { [ "$dd" = 1 ] || [ "${#pos[@]}" -ne 1 ]; }; then
        [ "${#pos[@]}" -eq 0 ] && [ "$detach" = 1 ] && { echo ''; return 0; }
        return 1    # paths, not a branch switch
    fi
    [ "${#pos[@]}" -eq 0 ] && { [ "$detach" = 1 ] && { echo ''; return 0; }; return 1; }
    a=${pos[0]}
    if is_dyn "$a" || [ "$a" = - ]; then echo '?'; return 0; fi
    [ "$detach" = 1 ] && { echo ''; return 0; }
    if [ -z "$dir" ]; then echo '?'; return 0; fi
    if "${gitq[@]}" -C "$dir" show-ref --verify -q "refs/heads/$a" 2>/dev/null; then
        printf '%s\n' "$a"; return 0
    fi
    if [ "$sub" = switch ]; then
        # switch <name> with no such branch: --guess makes it from origin/<name>.
        printf '%s\n' "$a"; return 0
    fi
    if "${gitq[@]}" -C "$dir" rev-parse -q --verify "$a^{commit}" >/dev/null 2>&1; then
        echo ''; return 0     # detached at a commit
    fi
    if "${gitq[@]}" -C "$dir" show-ref --verify -q "refs/remotes/origin/$a" 2>/dev/null; then
        printf '%s\n' "$a"; return 0   # --guess
    fi
    return 1    # a path
}

# moves_branch <subcommand> <args...>: the op makes a commit on the
# current branch (commit, merge other than --ff-only, cherry-pick, revert,
# am), not counting the forms that only stop, preview or stage.
moves_branch() {
    local sub=$1 a
    shift
    case "$sub" in commit|merge|cherry-pick|revert|am) ;; *) return 1 ;; esac
    for a in "$@"; do
        case "$sub:$a" in
            *:-h|*:--help|*:--abort|*:--quit) return 1 ;;
            commit:--dry-run) return 1 ;;
            merge:--ff-only|merge:--squash|merge:--no-commit) return 1 ;;
            cherry-pick:-n|cherry-pick:--no-commit|revert:-n|revert:--no-commit) return 1 ;;
            cherry-pick:--skip|revert:--skip|am:--skip|am:--show-current-patch*) return 1 ;;
        esac
    done
    return 0
}

main_walk() {
    local -a words=() rest_args=() dirs=()
    local t dir=$cwd
    tokenize "$command"
    TOK+=("$SEP")
    for t in "${TOK[@]}"; do
        if [ "${t:0:1}" != "$SEP" ]; then words+=("$t"); continue; fi
        [ "${#words[@]}" -gt 0 ] && main_segment "${words[@]}"
        words=()
        [ -z "$main_deny" ] || return 0
        case "$t" in
            "$SEP(") dirs+=("$dir") ;;
            "$SEP)") if [ "${#dirs[@]}" -gt 0 ]; then dir=${dirs[-1]}; unset 'dirs[-1]'; fi ;;
        esac
    done
}

# main_segment <word>...: one simple command. Updates dir and BR; sets
# main_deny / main_ask.
main_segment() {
    local -a w=("$@")
    local k=0 n=$# t gdir alt=0 envgit=0 sub gd br top why
    # Shell keywords and grouping in front of the command.
    while [ "$k" -lt "$n" ]; do
        case "${w[k]}" in
            '{'|'}'|'!'|if|then|else|elif|do|while|until|time) k=$((k + 1)) ;;
            *) break ;;
        esac
    done
    # Assignments, `command`, `env`, `sudo` before the command word.
    while [ "$k" -lt "$n" ]; do
        t=${w[k]}
        if [[ $t =~ ^$DYN?[A-Za-z_][A-Za-z0-9_]*= ]]; then
            [[ $t =~ ^$DYN?GIT_(DIR|WORK_TREE|INDEX_FILE|COMMON_DIR)= ]] && envgit=1
            k=$((k + 1)); continue
        fi
        case "$t" in
            command|env) k=$((k + 1))
                while [ "$k" -lt "$n" ] && [ "${w[k]:0:1}" = - ]; do
                    case "${w[k]}" in -u|-C|-S) k=$((k + 1)) ;; esac
                    k=$((k + 1))
                done ;;
            sudo) k=$((k + 1))
                while [ "$k" -lt "$n" ] && [ "${w[k]:0:1}" = - ]; do
                    case "${w[k]}" in -u|-g|-h|-p|-C|-D|-r|-t|-U) k=$((k + 1)) ;; esac
                    k=$((k + 1))
                done ;;
            *) break ;;
        esac
    done
    [ "$k" -lt "$n" ] || return 0
    t=${w[k]}
    case "$t" in
        cd|pushd)
            t=${w[k+1]:-}
            if [ -z "$t" ]; then dir=$HOME
            elif is_dyn "$t"; then dir=""
            else dir=$(resolve_dir "$t" "$dir")
            fi
            return 0 ;;
        gh)
            # gh pr checkout switches to a branch whose name is known only
            # from GitHub, so the branch is recorded as unknown ('?').
            if [ "${w[k+1]:-}" = pr ] && [ "${w[k+2]:-}" = checkout ] && [ -n "$dir" ]; then
                gd=$(git_dir_of "$dir"); [ -n "$gd" ] && BR[$gd]='?'
            fi
            return 0 ;;
        git|*/git) ;;
        *) return 0 ;;
    esac
    k=$((k + 1)); gdir=$dir
    # git's global options, up to the subcommand.
    while [ "$k" -lt "$n" ]; do
        t=${w[k]}
        case "$t" in
            -C) t=${w[k+1]:-}; k=$((k + 2))
                if is_dyn "$t" || [ -z "$gdir" ]; then gdir=""; else gdir=$(resolve_dir "$t" "$gdir"); fi ;;
            -c|--namespace|--config-env|--super-prefix) k=$((k + 2)) ;;
            --git-dir|--work-tree) alt=1; k=$((k + 2)) ;;
            --git-dir=*|--work-tree=*|--bare) alt=1; k=$((k + 1)) ;;
            -*) k=$((k + 1)) ;;
            *) break ;;
        esac
    done
    [ "$k" -lt "$n" ] || return 0
    sub=${w[k]}
    rest_args=("${w[@]:k+1}")
    gd=""
    [ -n "$gdir" ] && [ "$alt" = 0 ] && [ "$envgit" = 0 ] && gd=$(git_dir_of "$gdir")

    if [ "$sub" = switch ] || [ "$sub" = checkout ]; then
        if br=$(branch_after "$gdir" "$sub" "${rest_args[@]}"); then
            [ -n "$gd" ] && BR[$gd]=$br
        fi
        return 0
    fi
    moves_branch "$sub" "${rest_args[@]}" || return 0

    why=""
    if [ "$alt" = 1 ] || [ "$envgit" = 1 ]; then
        why="it names its repo with --git-dir/--work-tree or a GIT_* variable"
    elif [ -n "$inherited" ]; then
        why="the hook's environment has $inherited set, which the command inherits"
    fi
    if [ -n "$why" ]; then
        [ -n "$main_ask" ] || main_ask="'git $sub' may move this repo's experimental or main branch: the guard can't tell which repo it acts on, because $why."
        return 0
    fi
    # A repo that can't be resolved statically (cd "$W") is not gated: the
    # guard can't tell whether it is this repo.
    [ -n "$gd" ] || return 0
    [ -n "$project_common" ] && [ "$(common_dir "$gdir")" = "$project_common" ] || return 0
    if [ -n "${BR[$gd]+x}" ]; then
        br=${BR[$gd]}
    else
        br=$("${gitq[@]}" -C "$gdir" symbolic-ref -q --short HEAD 2>/dev/null || true)
    fi
    top=$("${gitq[@]}" -C "$gdir" rev-parse --show-toplevel 2>/dev/null || printf '%s' "$gdir")
    if [ "$br" = main ] || [ "$br" = experimental ]; then
        main_deny="'git $sub' here would move '$br' in $top"
    elif [ "$br" = '?' ] && [ -z "$main_ask" ]; then
        main_ask="'git $sub' in $top may land on 'experimental' or 'main': an earlier part of the line changes branch in a way the guard can't follow. In this repo both move only by PR. Run 'git branch --show-current' first, or split the line."
    fi
}

# all_plain <word>...: every word is a plain literal, usable as a pathspec.
all_plain() {
    local p
    for p in "$@"; do [[ $p =~ $plain_word_re ]] || return 1; done
}

while IFS= read -r seg; do
    seg=$(sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' <<<"$seg")
    [ -n "$seg" ] || continue
    if [[ $seg =~ ^cd([[:space:]]+([^[:space:]]+))?[[:space:]]*$ ]]; then
        if [ -n "${BASH_REMATCH[2]:-}" ]; then
            dir=$(resolve_dir "${BASH_REMATCH[2]}" "$dir")
        else
            dir=$HOME
        fi
        continue
    fi
    if [[ $seg =~ ^cd([[:space:]]|$) ]]; then
        # A cd the regex above can't read (quoted path with a space, extra
        # args): every later segment's repo is unknown.
        dir=""
        continue
    fi
    [[ $seg =~ $git_word_re ]] || continue

    gdir=$dir
    if [[ $seg =~ (^|[[:space:]])git[[:space:]]+-C[[:space:]]+([^[:space:]]+) ]]; then
        gdir=$(resolve_dir "${BASH_REMATCH[2]}" "$gdir")
    fi

    # checkout -B / switch -C / branch -f: asks when the branch already exists, or when
    # the repo it would be looked up in isn't known.
    b=$(branch_reset "$seg")
    if [ -n "$b" ] && [ -z "$branch_why" ]; then
        if [ -n "$unmodeled$inherited_why" ] || [ -z "$gdir" ] || ! [[ $b =~ $plain_word_re ]]; then
            branch_why="the guard can't tell whether branch '$b' already exists"
        else
            rc=0
            "${gitq[@]}" -C "$gdir" show-ref --verify -q "refs/heads/$b" 2>/dev/null || rc=$?
            if [ "$rc" = 0 ]; then
                branch_why="branch '$b' already exists"
            elif [ "$rc" != 1 ]; then
                branch_why="the guard couldn't look up branch '$b' in $gdir"
            fi
        fi
    fi

    op=$(classify "$seg")
    [ -n "$op" ] || continue

    # Global options before the subcommand: only a lone `-C <path>` is modelled.
    if [[ $seg =~ (^|[[:space:]])git[[:space:]]+- ]] \
        && ! [[ $seg =~ (^|[[:space:]])git[[:space:]]+-C[[:space:]]+[^-[:space:]][^[:space:]]*[[:space:]]+[a-z] ]]; then
        unverified="'$seg' passes git options before the subcommand that the guard doesn't model"
        continue
    fi
    if [ -z "$gdir" ]; then
        unverified="couldn't tell which repo '$seg' runs in (a variable, substitution or 'cd -' in the path)"
        continue
    fi
    g=("${gitq[@]}" -C "$gdir" --no-optional-locks)

    # Which changes the op destroys, scoped to its pathspecs when they are
    # plain words (otherwise the whole tree).
    treeish=""
    pathspec=()
    case "$op" in
        tracked)   uflags=(-uno) ;;
        untracked) uflags=(-unormal) ;;
        ignored)   uflags=(-unormal --ignored) ;;
        paths)
            uflags=(-uno)
            parse_checkout "$(sub_args "$seg" checkout | head -n 1)" || true
            # A lone word that resolves as a commit is a branch switch, which
            # carries local changes or refuses; otherwise git reads it as a
            # pathspec and discards its changes.
            if [ "$co_single" = 1 ] \
                && "${g[@]}" rev-parse -q --verify "${co_paths[0]}^{commit}" >/dev/null 2>&1; then
                continue
            fi
            p=("${co_paths[@]}")
            if [ -n "$co_first" ]; then
                if "${g[@]}" rev-parse -q --verify "$co_first^{tree}" >/dev/null 2>&1; then
                    treeish=$co_first
                else
                    p=("$co_first" "${p[@]}")
                fi
            fi
            if [ "$co_whole" = 0 ] && [ "${#p[@]}" -gt 0 ] && all_plain "${p[@]}"; then
                pathspec=(-- "${p[@]}")
            fi
            ;;
        rmpaths)
            uflags=(-uno)
            parse_rm "$(sub_args "$seg" rm | head -n 1)" || true
            if [ "${#rm_paths[@]}" -gt 0 ] && all_plain "${rm_paths[@]}"; then
                pathspec=(-- "${rm_paths[@]}")
            fi
            ;;
    esac
    if ! status=$("${g[@]}" status --porcelain "${uflags[@]}" "${pathspec[@]}" 2>/dev/null); then
        unverified="'git status' failed in $gdir, so the tree's state is unknown"
        continue
    fi
    # clean leaves tracked changes alone: count only what it deletes.
    if [ "$op" = untracked ] || [ "$op" = ignored ]; then
        status=$(grep -E '^(\?\?|!!) ' <<<"$status" || true)
    fi
    # Checking paths out of a tree-ish also overwrites untracked and ignored
    # files that exist in that tree-ish.
    if [ -n "$treeish" ]; then
        if ! untracked=$("${g[@]}" status --porcelain -uall --ignored=traditional "${pathspec[@]}" 2>/dev/null) \
            || ! intree=$("${g[@]}" ls-tree -r --name-only --full-tree "$treeish" 2>/dev/null); then
            unverified="'git status' failed in $gdir, so the tree's state is unknown"
            continue
        fi
        hit=$(sed -nE 's/^(\?\?|!!) //p' <<<"$untracked" | grep -Fx -f <(printf '%s\n' "$intree") || true)
        if [ -n "$hit" ]; then
            hit=$(grep -Fx -f <(sed 's/^/?? /' <<<"$hit"; sed 's/^/!! /' <<<"$hit") <<<"$untracked" || true)
            status+="${status:+$'\n'}$hit"
        fi
    fi
    if [ -n "$status" ]; then
        count=$((count + $(grep -c . <<<"$status")))
        dirty_lines+="in $gdir:"$'\n'$(sed 's/^/  /' <<<"$status")$'\n'
    fi
done < <(awk '{ gsub(/&&|\|\||;|\|/, "\n"); print }' <<<"$command")

if [[ $command =~ (commit|merge|cherry-pick|revert|am) ]]; then
    main_walk
fi

if [ "$count" -gt 0 ]; then
    # awk, not `grep . | head -n 21`: head exits after 21 lines, grep is still
    # writing, takes SIGPIPE, and under pipefail the assignment's status (141)
    # kills this hook before it answers. awk reads all of it and prints 21.
    listing=$(awk 'length && n++ < 21' <<<"$dirty_lines")
    if [ "$count" -gt 20 ]; then listing+=$'\n'"  ... ($count dirty paths in all)"; fi
    reason="This git command would discard uncommitted work -- the working tree is dirty ($count path(s), from git status --porcelain):
$listing
Denied rather than asked: an ask is a silent no-op under auto permission mode. Do not retry around this. Ask the user whether these changes can be lost -- they may be another session's work in a shared checkout -- or commit/stash them first."
    jq -n --arg reason "$reason" --arg count "$count" '{
        systemMessage: ("⛔ DESTRUCTIVE GIT COMMAND DENIED: dirty tree (" + $count + " path(s)); the agent was told to ask you first."),
        hookSpecificOutput: {
            hookEventName: "PreToolUse",
            permissionDecision: "deny",
            permissionDecisionReason: $reason,
            additionalContext: $reason
        }
    }'
    exit 0
fi

if [ -n "$main_deny" ]; then
    reason="Denied: $main_deny. In this repo experimental and main move only by PR: experimental by a PR from a branch, main by a promotion PR from experimental (AGENTS.md; skill ship). So commit, merge (other than --ff-only), cherry-pick, revert and am are denied on both. Do not retry around this. Create a branch first, in the same command line if you like (git switch -c <type>/<name> && git commit ...), or do the work in a worktree (skill use-a-worktree). A commit already made on either moves the way skill ship's step 2 describes."
    jq -n --arg reason "$reason" '{
        systemMessage: "⛔ GIT COMMAND ON MAIN OR EXPERIMENTAL DENIED: both move only by PR; the agent was told to branch first.",
        hookSpecificOutput: {
            hookEventName: "PreToolUse",
            permissionDecision: "deny",
            permissionDecisionReason: $reason,
            additionalContext: $reason
        }
    }'
    exit 0
fi

# --- Tier 3: ask ----------------------------------------------------------

reason=""
if [ -n "$main_ask" ]; then
    reason=$main_ask
fi
if [ -z "$reason" ] && [ -n "$unverified" ]; then
    reason="This git command discards uncommitted work if the tree is dirty, and the guard $unverified. Run 'git status --short' in that repo first; if anything is listed that isn't yours to drop, stop and ask the user."
fi

# git checkout -B / switch -C / branch -f (or a forced branch rename/copy)
# onto an existing branch: moves its pointer, leaving commits only on the old
# tip reachable only from the reflog.
if [ -z "$reason" ] && [ -n "$branch_why" ]; then
    reason="This resets a branch pointer ('checkout -B' / 'switch -C' / 'branch -f' / 'branch -M|-C') and $branch_why. Commits only on its current tip stop being reachable from any branch. Confirm they are safe to drop, or create a new branch instead."
fi

# git read-tree -u (with -m or --reset): writes the read tree into the
# working tree, overwriting local changes to the paths it updates.
if [ -z "$reason" ]; then
    while IFS= read -r a; do
        if [[ " $a " =~ [[:space:]](-[a-zA-Z]*u[a-zA-Z]*|--update)[[:space:]] ]]; then
            reason="'git read-tree -u' writes the tree it reads into the working tree, overwriting uncommitted changes to the paths it updates. Confirm nothing uncommitted is about to be lost."
            break
        fi
    done < <(sub_args "$command" read-tree)
fi

# The -f of a shell rm on the same line is not a git flag, so the two
# checks below that look for --force anywhere read the command without it.
no_shell_rm=$(without_shell_rm "$command")

# git push --force / -f
if [ -z "$reason" ] && grep -qE '\bpush\b' <<<"$command" \
    && grep -qE -- "$force_flag_re" <<<"$no_shell_rm" \
    && ! grep -qE -- "$safe_force_re" <<<"$command"; then
    reason="This looks like a force push (--force/-f, not --force-with-lease) -- it can overwrite remote history and silently discard someone else's commits. Confirm this is intended, or use --force-with-lease so it fails instead of overwriting unseen work."
fi

# git push --delete / -d <ref>, or the :branch colon-refspec deletion form
if [ -z "$reason" ] && grep -qE '\bpush\b' <<<"$command" \
    && grep -qE -- '--delete\b|(^|[[:space:]])-d([[:space:]]|$)|[[:space:]]:[A-Za-z]' <<<"$command"; then
    reason="This looks like it deletes a remote branch or tag. Confirm the ref is actually meant to go -- this is the routine post-merge cleanup step in the ship skill, but is otherwise hard to undo once someone else has fetched it."
fi

# git branch -D: force-deletes a branch even when its commits are merged
# nowhere else. Skill ship's post-merge cleanup uses -D only when the
# branch tip is the merged PR head (ship step 4), and -d otherwise.
# -d/--delete together with -f/--force is the same force delete.
branch_force_delete() {
    local a
    while IFS= read -r a; do
        a=" $a "
        if [[ $a =~ [[:space:]](-[a-zA-Z]*d[a-zA-Z]*|--delete)[[:space:]] ]] \
            && [[ $a =~ [[:space:]](-[a-zA-Z]*f[a-zA-Z]*|--force)[[:space:]] ]]; then
            return 0
        fi
    done < <(sub_args "$1" branch)
    return 1
}
if [ -z "$reason" ] && { { grep -qE '\bbranch\b' <<<"$command" \
    && grep -qE -- '(^|[[:space:]])-[a-zA-Z]*D[a-zA-Z]*([[:space:]]|$)' <<<"$command"; } \
    || branch_force_delete "$command"; }; then
    reason="'-D' force-deletes a branch even if it has commits not merged anywhere else. Skill ship uses it after a merge only when the branch tip is the merged PR head. Confirm the branch's commits are on experimental or are safe to lose."
fi

# history rewriting
if [ -z "$reason" ] && grep -qE '\b(filter-branch|filter-repo)\b' <<<"$command"; then
    reason="This rewrites repository history wholesale. Confirm this is really intended -- it changes commit hashes for everything downstream and can't be undone once pushed."
fi

# git stash drop / clear
if [ -z "$reason" ] && grep -qE '\bstash\b' <<<"$command" && grep -qE '\b(drop|clear)\b' <<<"$command"; then
    reason="This permanently discards stashed changes with no undo. Confirm the stash isn't still needed."
fi

# git restore onto the working tree, the newer spelling of `checkout -- .`
# (which tier 1 state-checks). It always gets an ask and is not
# state-checked. A bare `.` target gets one even with --staged, which only
# unstages. Telling the two apart needs per-segment parsing: an exception
# for --staged anywhere in the command would also skip the ask for a later
# `git restore .` on the same line. An ask that wasn't needed costs less
# than a missed one. --worktree/-w asks even for one file, matching the
# forced-checkout gate. `restore` must be followed by a space or end of
# line, not `\brestore\b`, so a path such as .../restore-root/ is not read
# as the verb. --pathspec-from-file counts as the whole tree, like `.`.
if [ -z "$reason" ] && grep -qE '\brestore([[:space:]]|$)' <<<"$command" \
    && { grep -qE -- '(^|[[:space:]])--worktree([[:space:]]|$)|(^|[[:space:]])-[wW]([[:space:]]|$)|(^|[[:space:]])--pathspec-from-file([[:space:]=]|$)' <<<"$command" \
         || grep -qE '\brestore([[:space:]]([^;|&]*[[:space:]])?)\.([[:space:]]|$)' <<<"$command"; }; then
    reason="'git restore' onto the working tree discards uncommitted changes with no undo -- the modern spelling of 'git checkout -- .', which this hook also catches. Confirm nothing uncommitted is about to be lost ('--staged .' only unstages but trips too; '--staged <file>' without a dot does not trip)."
fi

# git worktree remove --force: deletes a worktree even when it holds
# uncommitted or unpushed work. Plain `remove` refuses those, so only the
# forced form is matched. Skill ship's step 1 uses it, in its manual loop,
# to remove the throwaway check worktree.
if [ -z "$reason" ] && grep -qE '\bworktree([[:space:]]|$)' <<<"$command" \
    && grep -qE '\bremove([[:space:]]|$)' <<<"$command" \
    && grep -qE -- "$force_flag_re" <<<"$no_shell_rm"; then
    reason="'git worktree remove --force' deletes a worktree even when it holds uncommitted or unpushed changes -- plain 'remove' refuses those. Confirm the worktree has nothing unsaved (skill ship's step 1 uses it on its throwaway check worktree, so it is expected there)."
fi

# git push --mirror: makes the remote exactly match local, deleting every
# remote branch and tag that does not exist locally. --force rewrites only
# the refs the command names.
if [ -z "$reason" ] && grep -qE '\bpush\b' <<<"$command" \
    && grep -qE -- '(^|[[:space:]])--mirror([[:space:]]|$)' <<<"$command"; then
    reason="'git push --mirror' makes the remote exactly match local -- it deletes every remote branch and tag that does not exist locally, not just the refs named. Confirm that is really intended."
fi

if [ -n "$reason" ]; then
    jq -n --arg reason "$reason" '{
        systemMessage: ("⚠️  DESTRUCTIVE GIT COMMAND: " + $reason),
        hookSpecificOutput: {
            hookEventName: "PreToolUse",
            permissionDecision: "ask",
            permissionDecisionReason: $reason,
            additionalContext: $reason
        }
    }'
fi

exit 0

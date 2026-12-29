"""Fixture tests for the git guard's ask-tier patterns (see test_hooks.py).

The hook tests are split across test_hooks*.py so each runs in its own
process; the shared helpers are in hook_fixtures.py.
"""


from .hook_fixtures import (
    GIT_GUARD,
    GuardCase,
    git,
    needs_jq,
)


@needs_jq
class GitGuardAsks(GuardCase):
    """Commands the guard always asks about, because no state of the repo
    shows whether they are safe."""
    script = GIT_GUARD

    def test_force_push_asks(self):
        out = self.assertAsk(self.script, 'git push --force origin x',
                             'force push')
        self.assertIn('DESTRUCTIVE GIT COMMAND', out['systemMessage'])
        self.assertAsk(self.script, 'git push -f origin main')

    def test_force_flag_of_a_shell_rm_is_not_gits(self):
        self.assertAllSilent(self.script, (
            'git push origin x; rm -rf "$S"',
            'git worktree remove /tmp/wt-x && rm -f /tmp/wt.bak'))
        self.assertAsk(self.script, 'rm -rf "$S"; git push -f origin x',
                       'force push')
        self.assertAsk(self.script,
                       'rm -f a; git worktree remove --force /tmp/wt-x',
                       'worktree remove --force')

    def test_git_in_a_variable_asks(self):
        self.assertAllAsk(self.script, (
            '$g push -f origin x', 'g=git; $g push --force origin x',
            '"$g" push -f origin x', '${g} -C /tmp/x push -f origin x',
            '$g push origin --delete x', '$g stash drop', '$g branch -D x',
            '$g worktree remove --force /tmp/x', '$g restore .'))
        self.assertAllSilent(self.script, (
            '$g push origin x', '$g stash', '$g branch -d x',
            'dotnet restore .', 'docker push -q x; tail -f log'))

    def test_force_with_lease_passes(self):
        self.assertPass(self.script, 'git push --force-with-lease origin x')
        self.assertPass(self.script, 'git push --force-if-includes origin x')

    def test_push_delete_and_mirror_ask(self):
        self.assertAllAsk(self.script, (
            'git push origin --delete some-branch',
            'git push origin -d some-branch',
            'git push origin :some-branch', 'git push --mirror origin'))

    def test_branch_force_delete_asks(self):
        self.assertAsk(self.script, 'git branch -D stale-branch')
        self.assertAsk(self.script, 'git branch -d -f stale-branch')
        self.assertPass(self.script, 'git branch -d merged-branch')

    def test_history_rewrite_asks(self):
        self.assertAsk(self.script, 'git filter-branch --tree-filter x HEAD')
        self.assertAsk(self.script, 'git filter-repo --path x')

    def test_stash_drop_and_clear_ask(self):
        self.assertAsk(self.script, 'git stash drop stash@{0}')
        self.assertAsk(self.script, 'git stash clear')
        self.assertAsk(self.script, 'git stash -u && git stash drop')

    def test_restore_onto_worktree_asks(self):
        self.assertAllAsk(self.script, (
                    'git restore .', 'git restore --worktree .',
                    'git restore -W some-file.txt',
                    'git restore -w some-file.txt',
                    # --staged . only unstages, but the guard can't tell it
                    # from `restore .`, so it asks.
                    'git restore --staged .',
                    'git restore --staged file1 && git restore .',
                    'git restore . && echo --staged',
                    'git restore --pathspec-from-file=list.txt'))
        self.assertPass(self.script, 'git restore --staged some-file.txt')
        self.assertPass(self.script, 'git restore some-file.txt')

    def test_read_tree_update_asks(self):
        repo = self.repo()
        self.assertAllAsk(self.script, (
            'git read-tree -u --reset HEAD', 'git read-tree -m -u HEAD',
            'git read-tree -mu HEAD'), 'read-tree -u', cwd=repo)
        self.assertAllSilent(self.script, (
            'git read-tree HEAD', 'git read-tree -m HEAD'), cwd=repo)

    def test_worktree_remove_force_asks(self):
        self.assertAsk(self.script, 'git worktree remove --force /tmp/wt-x')
        self.assertPass(self.script, 'git worktree remove /tmp/wt-x')

    def test_branch_reset_onto_existing_asks(self):
        repo = self.repo()
        git(repo, 'branch', 'other')
        self.assertAllAsk(self.script, (
                    'git checkout -B other', 'git checkout -B other main',
                    'git switch -C other', 'git switch --force-create other',
                    f'git -C {repo} switch -C other',
                    'git branch -f other', 'git branch -f other main',
                    'git branch --force other HEAD', 'git branch -M main other',
                    'git branch -C other', 'git branch -m -f main other'),
            'already exists', cwd=repo)
        self.assertAllSilent(self.script, (
            'git checkout -B fresh', 'git switch -C fresh main',
            'git branch -f fresh', 'git branch -M fresh',
            'git branch -m other2', 'git branch fresh2'), cwd=repo)
        # Repo unknown: can't tell whether the branch exists, so ask.
        self.assertAsk(self.script, 'cd "$W" && git checkout -B fresh',
                       cwd=repo)

    def test_guard_words_inside_paths_pass(self):
        # `restore` and `remove` are read as verbs only when followed by a
        # space or the end, never as path fragments.
        self.assertPass(self.script,
                        'git add docs/restore-root/remove-me.md && '
                        'git status')

    def test_benign_commands_pass(self):
        self.assertAllSilent(self.script, (
            'git status -sb', 'git add -A', 'git log --oneline -5',
            'scripts/check', 'ls -la'))

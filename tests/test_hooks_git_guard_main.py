"""Fixture tests for the git guard's rule against commits on main and
experimental (see test_hooks.py).

The hook tests are split across test_hooks*.py so each runs in its own
process; the shared helpers are in hook_fixtures.py.
"""
import pathlib
import shutil
import tempfile

from .hook_fixtures import (
    git,
    GIT_GUARD,
    GuardCase,
    hook_env,
    needs_jq,
    neutral_dir,
    tearDownModule,
)


@needs_jq
class GitGuardMovingMain(GuardCase):
    """commit, merge (not --ff-only), cherry-pick, revert and am in this
    repo while on `main` are denied: main moves only by PR. "This repo" is
    $CLAUDE_PROJECT_DIR (or the hook's own checkout), compared by git
    common dir; other repos are not gated. The branch is tracked through
    the command line, and only git at command position counts."""
    script = GIT_GUARD

    def setUp(self):
        self.project = self.repo()
        git(self.project, 'branch', 'feat')
        self.env = hook_env(CLAUDE_PROJECT_DIR=self.project)

    def on(self, branch):
        git(self.project, 'switch', '-q', branch)

    def deny(self, commands, cwd=None):
        self.assertAllDeny(self.script, commands, 'move only by PR',
                           cwd=cwd or self.project, env=self.env)

    def ask(self, commands, cwd=None):
        self.assertAllAsk(self.script, commands, cwd=cwd or self.project,
                          env=self.env)

    def silent(self, commands, cwd=None):
        self.assertAllPass(self.script, commands, cwd=cwd or self.project,
                           env=self.env)

    def test_ops_that_move_main_deny(self):
        project = self.project
        self.deny(('git commit -am x', 'git commit --amend --no-edit',
                   'git add . && git commit -m x',
                   'git -c user.name=x commit -m x',
                   'git merge --no-ff feat', 'git merge feat',
                   'git cherry-pick abc123', 'git revert HEAD --no-edit',
                   'git am x.patch', 'git merge --continue',
                   'command git commit -m x', 'env A=b git commit -m x',
                   'sudo -u x git commit -m x', 'A=b /usr/bin/git commit -m x',
                   'echo "a; b" && git commit -m x'))
        out = self.assertDeny(self.script, 'git commit -m x', cwd=project,
                              env=self.env)
        self.assertIn('ON MAIN', out['systemMessage'])
        # The repo is found from the cwd, cd, git -C and subshells.
        self.deny((f'git -C {project} commit -m x', f'cd {project} && git commit -m x',
                   f'(cd {project} && git commit -m x)',
                   f'(cd {project} && git status) && git -C {project} commit -m x'),
                  cwd=neutral_dir())
        (project / 'sub').mkdir()
        self.deny(('git commit -m x',), cwd=project / 'sub')

    def test_ops_that_move_experimental_deny(self):
        git(self.project, 'branch', 'experimental')
        self.on('experimental')
        self.deny(('git commit -m x', 'git merge --no-ff feat',
                   'git cherry-pick abc123'))
        self.on('feat')
        self.deny(('git switch experimental && git commit -m x',))
        self.silent(('git commit -m x',
                     'git switch experimental && git merge --ff-only feat'))

    def test_routine_and_non_committing_forms_pass(self):
        self.silent(('git pull', 'git pull --ff-only',
                     'git merge --ff-only origin/main', 'git merge --abort',
                     'git merge --squash feat', 'git cherry-pick --abort',
                     'git cherry-pick -n abc', 'git revert --no-commit HEAD',
                     'git am --abort', 'git commit --dry-run',
                     'git commit-tree HEAD^{tree}', 'git status',
                     'git commit -h'))

    def test_quoted_text_is_not_a_command(self):
        self.silent(('grep -rn "git commit --amend" .agents/',
                     'git log --grep "git commit -m"',
                     'gh pr create --title t --body "Run git commit -m before pushing"',
                     "echo 'git merge feat; git commit -m x'",
                     'echo git commit',
                     'echo ok # git commit -m x',
                     'cat <<EOF\ngit commit -m x\nEOF'))
        # A quote inside a here-document doesn't swallow what follows it.
        self.deny(("cat <<'EOF'\ndon't\nEOF\ngit commit -m x",))

    def test_branching_first_on_the_same_line_passes(self):
        self.silent(('git switch -c feat/x && git commit -m x',
                     'git switch --create feat/x && git commit -m x',
                     'git checkout -b feat/x && git add -A && git commit -m x',
                     'git checkout -B feat2 && git commit -m x',
                     'git switch feat && git commit -m x',
                     'git checkout feat && git merge --no-ff main',
                     'git switch --detach && git commit -m x',
                     'git switch -c feat/x; git commit -m x'))

    def test_switching_to_main_on_the_same_line_denies(self):
        self.on('feat')
        self.silent(('git commit -m x', 'git checkout main -- tracked.txt && git commit -m x',
                     'git checkout main tracked.txt && git commit -m x'))
        self.deny(('git switch main && git commit -m x',
                   'git checkout main && git commit -m x',
                   'git checkout -f main && git cherry-pick abc',
                   'git switch -c main2 && git switch main && git commit -m x',
                   'git switch -C main && git commit -m x'))

    def test_unfollowable_branch_change_asks(self):
        self.on('feat')
        self.ask(('git switch - && git commit -m x',
                  'git checkout - && git commit -m x',
                  'git switch "$B" && git commit -m x',
                  'gh pr checkout 3 && git commit -m x'))
        # Followed again once a later switch names the branch.
        self.silent(('git switch - && git switch feat && git commit -m x',))

    def test_repo_named_by_git_dir_or_env_asks(self):
        self.ask(('git --git-dir=.git commit -m x',
                  'git --work-tree=. commit -m x',
                  'GIT_DIR=.git git commit -m x'))

    def test_linked_worktree_on_main_denies(self):
        # Another worktree of the same repo counts as this repo.
        self.on('feat')
        wt = pathlib.Path(tempfile.mkdtemp(prefix='git-guard-wt-')) / 'wt'
        self.addCleanup(shutil.rmtree, wt.parent, ignore_errors=True)
        git(self.project, 'worktree', 'add', '-q', str(wt), 'main')
        self.deny(('git commit -m x',), cwd=wt)
        self.silent(('git commit -m x',))

    def test_project_dir_spelled_through_a_symlink_or_subdir(self):
        link = self.project.parent / f'{self.project.name}-link'
        link.symlink_to(self.project)
        self.addCleanup(link.unlink)
        (self.project / 'sub').mkdir()
        for spelling in (link, self.project / 'sub'):
            self.assertDeny(self.script, 'git commit -m x', cwd=self.project,
                            env=hook_env(CLAUDE_PROJECT_DIR=spelling))

    def test_without_project_dir_the_hooks_own_checkout_is_the_project(self):
        hooks = self.project / '.agents' / 'hooks'
        hooks.mkdir(parents=True)
        copy = hooks / self.script.name
        shutil.copy2(self.script, copy)
        self.assertDeny(copy, 'git commit -m x', cwd=self.project)
        self.assertPass(copy, 'git commit -m x', cwd=self.repo())

    def test_other_repos_and_unresolvable_dirs_not_gated(self):
        project = self.project
        other = self.repo()   # on main, but not this repo
        self.silent(('git commit -m x', f'cd {other} && git merge feat'),
                    cwd=other)
        self.silent((f'cd {other} && git commit -m x',
                     f'git -C {other} commit -m x',
                     '(cd /tmp) && cd "$W" && git commit -m x'))
        git(project, 'switch', '-q', '--detach', 'main')
        self.silent(('git commit -m x',))

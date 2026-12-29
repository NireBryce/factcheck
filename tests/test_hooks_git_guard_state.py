"""Fixture tests for the git guard's repo-state checks (see test_hooks.py).

The hook tests are split across test_hooks*.py so each runs in its own
process; the shared helpers are in hook_fixtures.py.
"""
import shutil
from concurrent.futures import ThreadPoolExecutor

from .hook_fixtures import (
    bash_payload,
    decision,
    git,
    GIT_GUARD,
    GuardCase,
    hook_env,
    needs_jq,
    neutral_dir,
    run_guard,
    tearDownModule,
)


@needs_jq
class GitGuardStateChecked(GuardCase):
    """Tier 1: the verdict comes from `git status --porcelain` in the repo
    the command targets, not from the string."""
    script = GIT_GUARD

    STATE_CHECKED = ('git reset --hard', 'git reset --hard HEAD',
                     'git checkout .', 'git checkout -- .',
                     'git checkout -f main', 'git switch --discard-changes main',
                     'git clean -fd')

    def dirty_repo(self):
        """tracked.txt modified, other.txt committed and clean."""
        repo = self.repo()
        (repo / 'other.txt').write_text('o\n')
        git(repo, 'add', 'other.txt')
        git(repo, 'commit', '-q', '-m', 'other')
        (repo / 'tracked.txt').write_text('changed\n')
        return repo

    def test_clean_tree_allows_silently(self):
        # Ship's `reset --hard origin/experimental` recovery has nothing to lose on
        # a clean tree.
        repo = self.repo()
        self.assertAllSilent(self.script, self.STATE_CHECKED, cwd=repo)

    def test_dirty_tracked_denies_with_paths(self):
        repo = self.repo()
        (repo / 'tracked.txt').write_text('changed\n')
        self.assertAllDeny(self.script, self.STATE_CHECKED[:-1],
                           'tracked.txt', cwd=repo)
        self.assertDeny(self.script, 'git reset --hard', 'Ask the user',
                        cwd=repo)

    def test_many_dirty_paths_still_denies(self):
        # The hook lists at most 21 lines. It must still answer when git's
        # output is far longer.
        repo = self.repo()
        names = [f'dirty-{index:03d}-' + 'x' * 90 + '.txt' for index in range(120)]
        for name in names:
            (repo / name).write_text('a\n')
        git(repo, 'add', '.')
        git(repo, 'commit', '-q', '-m', 'many files')
        for name in names:
            (repo / name).write_text('b\n')
        out = self.assertDeny(self.script, 'git reset --hard',
                              '(120 dirty paths in all)', cwd=repo)
        reason = out['hookSpecificOutput']['permissionDecisionReason']
        self.assertIn('dirty-000-', reason)
        self.assertNotIn('dirty-119-', reason)

    def test_reset_ignores_untracked_and_clean_counts_them(self):
        repo = self.repo()
        (repo / 'scratch.txt').write_text('x\n')
        self.assertSilent(self.script, 'git reset --hard', cwd=repo)
        self.assertDeny(self.script, 'git clean -fd', 'scratch.txt', cwd=repo)

    def test_clean_ignores_tracked_changes(self):
        repo = self.repo()
        (repo / 'tracked.txt').write_text('changed\n')
        self.assertSilent(self.script, 'git clean -f', cwd=repo)

    def test_clean_x_counts_ignored(self):
        repo = self.repo()
        (repo / '.gitignore').write_text('result\n')
        git(repo, 'add', '.gitignore')
        git(repo, 'commit', '-q', '-m', 'ignore')
        (repo / 'result').write_text('x\n')
        self.assertSilent(self.script, 'git clean -fd', cwd=repo)
        self.assertDeny(self.script, 'git clean -fdx', 'result', cwd=repo)

    def test_git_C_and_cd_pick_the_repo(self):
        clean, dirty = self.repo(), self.repo()
        (dirty / 'tracked.txt').write_text('changed\n')
        self.assertDeny(self.script, f'git -C {dirty} reset --hard', cwd=clean)
        self.assertDeny(self.script, f'cd {dirty} && git reset --hard',
                        cwd=clean)
        self.assertSilent(self.script, f'git -C {clean} reset --hard',
                          cwd=dirty)

    def test_unmodeled_shapes_never_allow_silently(self):
        # With anything but plain cd and git segments, the guard can't tell
        # which repo the command acts on, so each must at least ask.
        clean, dirty = self.repo(), self.repo()
        (dirty / 'tracked.txt').write_text('changed\n')
        spaced = dirty.parent / f'{dirty.name} sp'
        dirty.rename(spaced)
        self.addCleanup(shutil.rmtree, spaced, ignore_errors=True)
        commands = (
            f"(cd '{spaced}' && git reset --hard)",
            f"{{ cd '{spaced}'; git reset --hard; }}",
            f"cd '{spaced}' && git reset --hard",
            f"git --git-dir='{spaced}/.git' --work-tree='{spaced}' reset --hard",
            f"git -c core.x=y -C '{spaced}' reset --hard",
            f"git -C='{spaced}' reset --hard",
            f"pushd '{spaced}'; git reset --hard",
            "bash -c 'git reset --hard'",
            f"sh -c \"cd '{spaced}' && git reset --hard\"",
            f"GIT_DIR='{spaced}/.git' git reset --hard",
            f"cd '{spaced}' & git reset --hard",
            f"if cd '{spaced}'; then git reset --hard; fi",
            f"cd '{spaced}'; \\git reset --hard",
            f"cd '{spaced}'; /usr/bin/git reset --hard",
            f"g=git; cd '{spaced}'; $g reset --hard",
            f"alias g=git; cd '{spaced}'; g reset --hard",
        )
        with ThreadPoolExecutor(max_workers=8) as pool:
            outs = list(pool.map(
                lambda command: run_guard(self.script, bash_payload(command, clean)),
                commands))
        for cmd, out in zip(commands, outs):
            self.assertIn(decision(out), ('ask', 'deny'),
                          f'allowed silently: {cmd!r}\nstdout was: {out}')
        # git accepts a unique prefix of --hard.
        self.assertDeny(self.script, 'git reset --har', 'tracked.txt',
                        cwd=spaced)

    def test_plain_shapes_on_clean_tree_still_pass(self):
        repo = self.repo()
        self.assertAllSilent(self.script, (
            'git reset --hard origin/experimental',
            f'cd {repo} && git reset --hard',
            'git fetch origin && git reset --hard origin/experimental',
            f'git -C {repo} checkout -- .',
            'git status --short\ngit reset --hard HEAD~0'), cwd=repo)

    def test_unresolvable_dir_and_non_repo_ask(self):
        self.assertAsk(self.script, 'cd "$W" && git reset --hard',
                       'git status --short', cwd=self.repo())
        self.assertAsk(self.script, 'git reset --hard')   # neutral_dir()

    def test_deny_outranks_ask(self):
        repo = self.repo()
        (repo / 'tracked.txt').write_text('changed\n')
        self.assertDeny(self.script,
                        'git reset --hard && git push -f origin x', cwd=repo)
        # Clean tree: the allowed reset doesn't swallow the force push.
        self.assertAsk(self.script,
                       'git reset --hard && git push -f origin x',
                       cwd=self.repo())

    def test_inherited_git_dir(self):
        # An inherited GIT_DIR retargets git. The status
        # runs with it cleared, so it reads the target repo...
        clean, dirty = self.repo(), self.repo()
        (dirty / 'tracked.txt').write_text('changed\n')
        self.assertDeny(self.script, 'git reset --hard', cwd=dirty,
                        env=hook_env(GIT_DIR=clean / '.git'))
        # ...but the command inherits it, so a clean verdict is unverified.
        for var in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'):
            env = hook_env(**{var: clean / '.git'})
            self.assertAsk(self.script, 'git reset --hard', cwd=clean, env=env)
            self.assertSilent(self.script, 'git status', cwd=clean, env=env)

    def test_checkout_paths_on_dirty_path_denies(self):
        repo = self.dirty_repo()
        self.assertAllDeny(self.script, (
                    'git checkout -- tracked.txt',
                    'git checkout HEAD -- tracked.txt',
                    'git checkout HEAD tracked.txt',
                    'git checkout tracked.txt other.txt',
                    'git checkout --theirs tracked.txt',
                    'git checkout -- ./', 'git checkout -- :/',
                    'git checkout main .', 'git checkout main -- .',
                    'git checkout tracked.txt', 'git checkout ./',
                    'git rm -f tracked.txt', 'git rm -rf .',
                    'git rm --force -- tracked.txt'),
            'tracked.txt', cwd=repo)

    def test_checkout_paths_on_clean_path_passes(self):
        # Another file being dirty doesn't block discarding a clean one, and
        # a lone word that resolves as a commit is a branch switch.
        repo = self.dirty_repo()
        self.assertAllSilent(self.script, (
                    'git checkout -- other.txt',
                    'git checkout HEAD -- other.txt',
                    'git checkout main other.txt', 'git checkout other.txt',
                    'git checkout main', 'git checkout HEAD~0',
                    'git checkout -', 'git rm -f other.txt'), cwd=repo)

    def test_unplain_pathspec_checks_whole_tree(self):
        self.assertDeny(self.script, 'git checkout -- *', 'tracked.txt',
                        cwd=self.dirty_repo())
        # The tree is clean, but the guard asks, because it does not expand
        # a glob.
        self.assertAsk(self.script, 'git checkout -- *', cwd=self.repo())
        self.assertAsk(self.script, 'git checkout *.txt', cwd=self.repo())

    def test_checkout_from_treeish_counts_overwritten_untracked(self):
        repo = self.repo()
        git(repo, 'checkout', '-q', '-b', 'side')
        (repo / 'new.txt').write_text('side\n')
        git(repo, 'add', 'new.txt')
        git(repo, 'commit', '-q', '-m', 'side')
        git(repo, 'checkout', '-q', 'main')
        (repo / 'new.txt').write_text('mine\n')
        self.assertDeny(self.script, 'git checkout side -- new.txt',
                        'new.txt', cwd=repo)
        self.assertDeny(self.script, 'git checkout side .', 'new.txt',
                        cwd=repo)
        self.assertSilent(self.script, 'git checkout side -- tracked.txt',
                          cwd=repo)

    def test_pathspec_from_file_targets_whole_tree(self):
        repo = self.dirty_repo()
        (repo / 'list.txt').write_text('other.txt\n')
        self.assertAllDeny(self.script, (
            'git checkout --pathspec-from-file=list.txt',
            'git checkout --pathspec-from-file list.txt',
            'git checkout --pathspec-from-file main',
            'git rm -f --pathspec-from-file=list.txt'), 'tracked.txt', cwd=repo)

    def test_rm_f_is_not_clean_f(self):
        # The op is read from git's subcommand position, not from a word.
        repo = self.repo()
        (repo / 'scratch.txt').write_text('x\n')
        self.assertSilent(self.script, 'git rm -f tracked.txt', cwd=repo)
        self.assertDeny(self.script, 'git clean -f', 'scratch.txt', cwd=repo)

    def test_shell_rm_is_not_git_rm(self):
        # The first four are commands that agents ran in this repository,
        # with shorter paths.
        self.assertAllSilent(self.script, (
            'rm -rf $S/base && mkdir $S/base && '
            'git archive HEAD factcheck | tar -x -C $S/base',
            'cd /tmp/x && rm -rf shallow && '
            'git clone -q --depth 1 --branch docs/wiki "file:///repo" shallow',
            'S=/tmp/x\nrm -rf $S/old; mkdir $S/old\ngit diff --stat',
            'for name in a b; do rm -rf "$S/$name"; done; git status',
            'rm -rf build', '(rm -f "$log")', 'if true; then rm -f "$x"; fi',
            'rm -f "$log" & rm -f "$out"; rm -rf "$S"'), cwd=self.dirty_repo())

    def test_git_rm_in_any_spelling_still_asks(self):
        repo = self.dirty_repo()
        self.assertAllAsk(self.script, (
            'g=git; $g rm -f tracked.txt', 'alias g=git; g rm -f tracked.txt',
            '"git" rm -f tracked.txt', '$g \\\nrm -f tracked.txt',
            '$g -C a\\; rm -f tracked.txt',
            'rm -rf "$S"; $g rm -f tracked.txt',
            'rm -rf "$S" && $g reset --hard',
            'rm -rf "$($g reset --hard)"', 'rm -rf `$g reset --hard`',
            'rm -rf "$S"; $g checkout -f main',
            'rm -rf "$S"; $g clean -fd', '($g clean -fd; rm -f a)',
            '$g clean -fd; true', 'rm -rf "$($g clean -fd)"'), cwd=repo)
        self.assertDeny(self.script, 'rm -rf "$S"; git rm -f tracked.txt',
                        'tracked.txt', cwd=repo)

    def test_everyday_commands_untouched(self):
        # Even with a dirty tree these lose nothing and stay silent.
        repo = self.dirty_repo()
        self.assertAllSilent(self.script, (
                    'git checkout -b x', 'git checkout -b y origin/main',
                    'git switch -c z', 'git stash', 'git stash -u',
                    'git stash push -m wip', 'git stash pop',
                    'git rm --cached tracked.txt', 'git rm -r --cached .',
                    'git rm other.txt', 'git status', 'git branch -d x',
                    'git log --grep checkout main other'), cwd=repo)

    def test_status_runs_without_fsmonitor(self):
        # A repo-configured fsmonitor program never runs from the guard.
        repo = self.repo()
        marker = repo.parent / f'{repo.name}-fsmonitor-ran'
        hook = repo.parent / f'{repo.name}-fsmonitor.sh'
        hook.write_text(f'#!/bin/sh\ntouch {marker}\nexit 1\n')
        hook.chmod(0o755)
        self.addCleanup(lambda: hook.unlink(missing_ok=True))
        self.addCleanup(lambda: marker.unlink(missing_ok=True))
        git(repo, 'config', 'core.fsmonitor', str(hook))
        git(repo, 'status', '--porcelain')
        self.assertTrue(marker.exists(), 'fixture: fsmonitor not invoked')
        marker.unlink()
        for cmd in ('git reset --hard', 'git checkout tracked.txt',
                    'git rm -f tracked.txt', 'git checkout -B other',
                    'git commit -m x'):
            run_guard(self.script, bash_payload(cmd, repo),
                      hook_env(CLAUDE_PROJECT_DIR=repo))
            self.assertFalse(marker.exists(), cmd)

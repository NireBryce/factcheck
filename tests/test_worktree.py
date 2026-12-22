"""scripts/worktree.py (new, prune) in throwaway repos with a bare
`origin` and a fake `gh` on PATH that records no PR unless told to. prune
is checked for what it removes AND what it must leave: dirty, unlanded,
pushed-but-empty, too fresh, protected, outside the root, the experimental
checkout, the worktree it runs in.

Adapted from nixos-configs' .agents/scripts/test_worktree.py."""

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WT = ROOT / 'scripts' / 'worktree.py'

# Answers `gh pr list --head <b>` from $FAKE_PRS ({branch: [pr, ...]}).
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
prs = json.loads(os.environ.get("FAKE_PRS", "{}"))
if a[:2] == ["pr", "list"] and "--head" in a:
    print(json.dumps(prs.get(a[a.index("--head") + 1], [])))
    sys.exit(0)
sys.exit("fake gh: unhandled " + " ".join(a))
'''


def git_env(**extra):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('GIT_')}
    env.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.invalid',
               GIT_COMMITTER_NAME='t',
               GIT_COMMITTER_EMAIL='t@example.invalid',
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', **extra)
    return env


ENV = git_env()


def git(cwd, *args):
    return subprocess.run(['git', '-C', str(cwd), *args], check=True,
                          capture_output=True, text=True,
                          env=ENV).stdout.strip()


def commit(cwd, name, text='x\n'):
    (Path(cwd) / name).write_text(text)
    git(cwd, 'add', name)
    git(cwd, 'commit', '-qm', f'add {name}')


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.t = Path(os.path.realpath(self.tmp.name))
        bin_ = self.t / 'bin'
        bin_.mkdir()
        (bin_ / 'gh').write_text(FAKE_GH)
        (bin_ / 'gh').chmod(0o755)
        self.env = git_env(PATH=f"{bin_}:{os.environ['PATH']}")
        self.env.pop('AGENT_SCRATCH', None)
        self.origin = self.t / 'origin.git'
        git(self.t, 'init', '-q', '--bare', '-b', 'experimental', str(self.origin))
        self.repo = self.t / 'repo'
        git(self.t, 'init', '-q', '-b', 'experimental', str(self.repo))
        commit(self.repo, 'base')
        git(self.repo, 'remote', 'add', 'origin', str(self.origin))
        git(self.repo, 'push', '-qu', 'origin', 'experimental')
        self.root = self.t / 'scratch'

    def run_(self, *args, cwd=None, env=None):
        return subprocess.run([str(WT), *args], cwd=cwd or self.repo,
                              env=env or self.env, text=True,
                              capture_output=True)

    def new(self, branch, *more):
        result = self.run_('new', branch, '--root', str(self.root), *more)
        self.assertEqual(result.returncode, 0, result.stderr)
        return Path(result.stdout.strip())

    def worktrees(self):
        return [line[9:] for line in git(self.repo, 'worktree', 'list',
                                         '--porcelain').splitlines()
                if line.startswith('worktree ')]

    def branches(self):
        return git(self.repo, 'branch', '--format=%(refname:short)').split()


class NewTest(Base):
    def test_creates_and_prints_only_the_path(self):
        result = self.run_('new', 'feat/a-b', '--root', str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"{self.root / 'wt-a-b'}\n")
        path = self.root / 'wt-a-b'
        self.assertEqual(git(path, 'branch', '--show-current'), 'feat/a-b')
        self.assertEqual(git(path, 'rev-parse', 'HEAD'),
                         git(self.repo, 'rev-parse', 'origin/experimental'))

    def test_env_root_and_base(self):
        commit(self.repo, 'local-only')  # local experimental ahead of origin
        env = dict(self.env, AGENT_SCRATCH=str(self.root))
        result = self.run_('new', 'plain', 'experimental', env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        path = self.root / 'wt-plain'
        self.assertEqual(result.stdout.strip(), str(path))
        self.assertEqual(git(path, 'rev-parse', 'HEAD'),
                         git(self.repo, 'rev-parse', 'experimental'))

    def test_default_root_is_the_main_checkouts_claude_worktrees(self):
        # the same directory whether run from the main checkout or a
        # linked worktree
        expected = self.repo / '.claude' / 'worktrees'
        result = self.run_('new', 'feat/one')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(expected / 'wt-one'))
        result = self.run_('new', 'feat/two', cwd=expected / 'wt-one')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(expected / 'wt-two'))

    def test_refuses_existing_branch_path_or_remote(self):
        self.new('feat/a')
        result = self.run_('new', 'feat/a', '--root', str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn('refs/heads/feat/a already exists', result.stderr)
        result = self.run_('new', 'fix/a', '--root', str(self.root))  # same dir
        self.assertEqual(result.returncode, 1)
        self.assertIn('wt-a already exists', result.stderr)
        self.assertNotIn('fix/a', self.branches())
        git(self.repo, 'push', '-q', 'origin', 'experimental:refs/heads/feat/r')
        result = self.run_('new', 'feat/r', '--root', str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn('refs/remotes/origin/feat/r already exists',
                      result.stderr)

    def test_refuses_unusable_name(self):
        result = self.run_('new', 'feat/a b', '--root', str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn('not a usable branch name', result.stderr)


class PruneTest(Base):
    def setUp(self):
        super().setUp()
        # landed: one commit, cherry-picked onto origin's experimental (new SHA)
        self.landed = self.new('feat/landed')
        commit(self.landed, 'l')
        git(self.landed, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/landed')
        git(self.repo, 'cherry-pick', '-x',
            git(self.landed, 'rev-parse', 'HEAD'))
        git(self.repo, 'push', '-q', 'origin', 'experimental')
        git(self.repo, 'push', '-q', 'origin', '--delete', 'feat/landed')
        # unlanded, pushed
        self.open_ = self.new('feat/open')
        commit(self.open_, 'o')
        git(self.open_, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/open')
        # landed but dirty
        self.dirty = self.new('feat/dirty')
        (self.dirty / 'base').write_text('changed\n')
        # fresh: nothing ahead, never pushed
        self.fresh = self.new('feat/fresh')
        # pushed, nothing ahead
        self.pushed = self.new('feat/pushed')
        git(self.pushed, 'push', '-q', 'origin', 'HEAD:refs/heads/feat/pushed')
        # detached at experimental: what ship.py land leaves
        self.detached = self.root / 'wt-detached'
        git(self.repo, 'worktree', 'add', '-q', '--detach',
            str(self.detached), 'origin/experimental')
        # under the root but not made by `new` (a harness's own worktree):
        # never touched, even though it's fresh
        self.foreign = self.root / 'agent-1234'
        git(self.repo, 'worktree', 'add', '-q', str(self.foreign), '-b',
            'worktree-agent-1234', 'origin/experimental')
        # outside the root: never touched, even though it's fresh
        self.outside = self.t / 'elsewhere'
        git(self.repo, 'worktree', 'add', '-q', str(self.outside), '-b',
            'feat/outside', 'origin/experimental')

    def prune(self, *more, env=None):
        return self.run_('prune', '--root', str(self.root), '--min-age', '0',
                         *more, env=env)

    def line(self, out, path):
        return next(line for line in out.splitlines()
                    if f'  {path}  ' in line)

    def test_dry_run_reports_and_removes_nothing(self):
        before = self.worktrees()
        result = self.prune()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.worktrees(), before)
        out = result.stdout
        self.assertTrue(self.line(out, self.landed).startswith('remove'))
        self.assertIn('1 ahead, landed; not on origin',
                      self.line(out, self.landed))
        self.assertIn('NOT landed; on origin', self.line(out, self.open_))
        self.assertTrue(self.line(out, self.dirty).startswith('keep'))
        self.assertIn('dirty', self.line(out, self.dirty))
        self.assertTrue(self.line(out, self.fresh).startswith('remove'))
        self.assertIn('pushed, nothing ahead', self.line(out, self.pushed))
        self.assertTrue(self.line(out, self.detached).startswith('remove'))
        self.assertNotIn(str(self.outside), out)
        self.assertNotIn(str(self.foreign), out)
        self.assertNotIn(f'  {self.repo}  ', out)
        self.assertIn('3 removable; nothing done', out)

    def test_yes_removes_exactly_the_safe_ones(self):
        result = self.prune('--yes')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        left = set(self.worktrees())
        for path in (self.landed, self.fresh, self.detached):
            self.assertNotIn(str(path), left)
            self.assertFalse(path.exists())
        for path in (self.open_, self.dirty, self.pushed, self.outside,
                     self.foreign, self.repo):
            self.assertIn(str(path), left)
        names = self.branches()
        self.assertNotIn('feat/landed', names)
        self.assertNotIn('feat/fresh', names)
        for kept in ('feat/open', 'feat/dirty', 'feat/pushed', 'feat/outside'):
            self.assertIn(kept, names)
        self.assertEqual((self.dirty / 'base').read_text(), 'changed\n')

    def age(self, path, minutes):
        """Backdates the worktree's HEAD and index, which prune ages by."""
        gitdir = Path(git(path, 'rev-parse', '--absolute-git-dir'))
        when = time.time() - minutes * 60
        for name in ('HEAD', 'index'):
            if (gitdir / name).exists():
                os.utime(gitdir / name, (when, when))

    def merged(self, branch, oid):
        return dict(self.env, FAKE_PRS=json.dumps(
            {branch: [{'number': 3, 'state': 'MERGED', 'headRefOid': oid}]}))

    def test_merged_pr_counts_as_landed(self):
        # pushed, nothing ahead, and gh records a merged PR whose head is
        # this tip: a merge-commit landing, which patch-id can't see
        self.age(self.pushed, 120)
        env = self.merged('feat/pushed', git(self.pushed, 'rev-parse', 'HEAD'))
        result = self.prune(env=env)
        line = self.line(result.stdout, self.pushed)
        self.assertIn('landed (PR merged)', line)
        self.assertTrue(line.startswith('remove'), line)

    def test_merged_pr_of_an_old_same_named_branch_is_not_landed(self):
        # pushed, nothing ahead; the only merged PR from that name had
        # another head (an ancestor of this tip, as experimental's history is)
        self.age(self.pushed, 120)
        env = self.merged('feat/pushed', git(self.repo, 'rev-parse',
                                             'origin/experimental~1'))
        line = self.line(self.prune(env=env).stdout, self.pushed)
        self.assertTrue(line.startswith('keep'), line)
        self.assertIn('pushed, nothing ahead', line)

    def test_merged_pr_does_not_bypass_min_age(self):
        # a brand-new branch reusing a merged PR's name, even one whose head
        # is this very tip, is kept until it is --min-age old
        tip = git(self.fresh, 'rev-parse', 'HEAD')
        env = self.merged('feat/fresh', tip)
        result = self.run_('prune', '--root', str(self.root), '--yes',
                           env=env)
        line = self.line(result.stdout, self.fresh)
        self.assertTrue(line.startswith('keep'), line)
        self.assertIn('touched 0m ago', line)
        self.assertTrue(self.fresh.exists())
        self.assertIn('feat/fresh', self.branches())

    def test_never_removes_a_protected_branch(self):
        # a clean worktree on experimental/main/master that otherwise reads
        # as fresh or landed must keep its worktree AND its branch
        git(self.repo, 'switch', '-q', '--detach')  # frees experimental
        for name in ('experimental', 'main', 'master'):
            path = self.root / f'wt-prot-{name}'
            if name == 'experimental':
                git(self.repo, 'worktree', 'add', '-q', str(path),
                    'experimental')
            else:
                git(self.repo, 'worktree', 'add', '-q', str(path), '-b', name,
                    'origin/experimental')
            env = self.merged(name, git(path, 'rev-parse', 'HEAD'))
            self.age(path, 120)
            result = self.prune('--yes', env=env)
            line = self.line(result.stdout, path)
            self.assertTrue(line.startswith('keep'), result.stdout)
            self.assertIn('protected', line)
            self.assertTrue(path.exists())
            self.assertIn(name, self.branches())

    def test_min_age_protects_a_new_worktree(self):
        result = self.run_('prune', '--root', str(self.root), '--yes')
        self.assertIn('touched 0m ago', self.line(result.stdout, self.fresh))
        self.assertTrue(self.fresh.exists())
        self.assertFalse(self.landed.exists())

    def test_never_removes_the_worktree_it_runs_in(self):
        result = self.run_('prune', '--root', str(self.root), '--min-age',
                           '0', '--yes', cwd=self.fresh)
        self.assertIn('the worktree this runs in', result.stdout)
        self.assertTrue(self.fresh.exists())


if __name__ == '__main__':
    unittest.main()

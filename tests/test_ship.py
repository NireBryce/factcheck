"""scripts/ship.py against a fake `gh` on PATH, in throwaway repos with a
bare `origin`: the checks before a merge, `land`'s merge and cleanup,
`pr`'s push and body check, `commit`'s paths, refused branches and
trailers, and `each`'s run on every commit. Nothing here talks to GitHub.
The fake gh answers from a JSON state file and, on `pr merge`, does what
GitHub would: moves origin's experimental to the PR head and
(delete-on-merge) deletes the remote branch.

Adapted from nixos-configs' .agents/scripts/test_ship.py."""

import importlib.util
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIP = ROOT / 'scripts' / 'ship.py'
spec = importlib.util.spec_from_file_location('ship', SHIP)
ship = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ship)

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
st_path = os.environ["FAKE_STATE"]
st = json.load(open(st_path))
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write("gh " + " ".join(sys.argv[1:]) + "\n")
a = sys.argv[1:]
pr = st.get("pr", {})
if a[:2] == ["pr", "checks"]:
    sys.exit(st.get("checks_rc", 0))
if a[:2] == ["pr", "view"]:
    if "-q" in a:
        print(pr["state"]); sys.exit(0)
    seq = st.get("status_seq")
    if seq:
        pr["mergeStateStatus"] = seq.pop(0)
        json.dump(st, open(st_path, "w"))
    print(json.dumps(pr)); sys.exit(0)
if a[:2] == ["pr", "list"] and "--base" in a:
    if st.get("list_rc"):
        sys.exit(st["list_rc"])
    base = a[a.index("--base") + 1]
    print(json.dumps([{"number": n}
                      for n in st.get("children", {}).get(base, [])]))
    sys.exit(0)
if a[:2] in (["pr", "create"], ["pr", "edit"]):
    print("https://example/pull/8"); sys.exit(st.get("create_rc", 0))
if a[:2] in (["release", "create"], ["release", "edit"]):
    print("https://example/releases/v1"); sys.exit(st.get("release_rc", 0))
if a[:2] == ["pr", "merge"]:
    if st.get("merge_rc"):
        print("merge refused", file=sys.stderr); sys.exit(st["merge_rc"])
    git = ["git", "-C", st["origin"]]
    subprocess.run(git + ["update-ref", "refs/heads/experimental", pr["headRefOid"]], check=True)
    if not st.get("keep_remote"):
        subprocess.run(git + ["update-ref", "-d", "refs/heads/" + pr["headRefName"]], check=True)
    pr["state"] = "MERGED"
    json.dump(st, open(st_path, "w")); sys.exit(0)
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
        self.log = self.t / 'log'
        self.log.write_text('')
        self.state = self.t / 'state.json'
        self.env = git_env(PATH=f"{bin_}:{os.environ['PATH']}",
                           FAKE_LOG=str(self.log),
                           FAKE_STATE=str(self.state),
                           SHIP_RETRY_SECONDS='0')
        # origin (bare) with experimental; a clone that pushed it
        self.origin = self.t / 'origin.git'
        git(self.t, 'init', '-q', '--bare', '-b', 'experimental', str(self.origin))
        self.repo = self.t / 'repo'
        git(self.t, 'init', '-q', '-b', 'experimental', str(self.repo))
        commit(self.repo, 'base')
        git(self.repo, 'remote', 'add', 'origin', str(self.origin))
        git(self.repo, 'push', '-qu', 'origin', 'experimental')

    def feature(self, cwd, commit_count=1, name='feat/x'):
        git(cwd, 'switch', '-qc', name, 'origin/experimental')
        for index in range(commit_count):
            commit(cwd, f'{name.replace("/", "-")}-{index}')
        git(cwd, 'push', '-qu', 'origin', name)
        return git(cwd, 'rev-parse', 'HEAD')

    def pr(self, head, oid, commit_count=1, **over):
        pr_data = dict(url='https://example/pull/7', title='feat: x',
                       state='OPEN', isDraft=False, additions=3, deletions=1,
                       changedFiles=1, mergeable='MERGEABLE',
                       mergeStateStatus='CLEAN', baseRefName='experimental',
                       headRefName=head, headRefOid=oid,
                       isCrossRepository=False,
                       commits=[dict(oid=f'{index:040d}',
                                     messageHeadline=f'c{index}')
                                for index in range(commit_count)])
        pr_data.update(over)
        return pr_data

    def set_state(self, pr, **extra):
        self.state.write_text(json.dumps(dict(pr=pr, origin=str(self.origin),
                                              **extra)))

    def ship(self, *args, cwd=None, stdin=None):
        """Runs ship.py; `land` gets `--head` set to the PR head in the
        state file (what `ready` would have shown) unless one is given."""
        if args[:1] == ('land',) and '--head' not in args:
            oid = json.loads(self.state.read_text())['pr'].get('headRefOid')
            args = (*args, '--head', oid or '')
        return self.raw(*args, cwd=cwd, stdin=stdin)

    def raw(self, *args, cwd=None, stdin=None):
        return subprocess.run([sys.executable, str(SHIP), *args],
                              cwd=cwd or self.repo, env=self.env, text=True,
                              input=stdin, capture_output=True)

    def calls(self):
        return self.log.read_text().splitlines()

    def branches(self, cwd=None):
        return git(cwd or self.repo, 'branch',
                   '--format=%(refname:short)').split()

    def remote_has(self, name):
        return subprocess.run(['git', '-C', str(self.origin), 'rev-parse',
                               '-q', '--verify', f'refs/heads/{name}'],
                              capture_output=True, env=ENV).returncode == 0

    def worktree_count(self):
        return git(self.repo, 'worktree', 'list',
                   '--porcelain').count('worktree ')


class GateTest(unittest.TestCase):
    def gate_data(self, **over):
        pr_data = dict(state='OPEN', isDraft=False, mergeStateStatus='CLEAN',
                       mergeable='MERGEABLE', baseRefName='experimental',
                       headRefName='feat/x', isCrossRepository=False,
                       headRefOid='b' * 40, commits=[{}])
        pr_data.update(over)
        return pr_data

    def test_clean_passes(self):
        self.assertEqual(ship.gate_problems(self.gate_data()), [])

    def test_mergeable_is_not_ci(self):
        problems = ship.gate_problems(
            self.gate_data(mergeStateStatus='BLOCKED'))
        self.assertEqual(len(problems), 1)
        self.assertIn('BLOCKED', problems[0])
        self.assertIn('only means no conflicts', problems[0])

    def test_other_base_refused(self):
        problems = ship.gate_problems(self.gate_data(baseRefName='release'))
        self.assertTrue(any('not experimental' in problem for problem in problems), problems)

    def test_fork_head_refused(self):
        problems = ship.gate_problems(self.gate_data(isCrossRepository=True))
        self.assertTrue(any('another repository' in problem
                            for problem in problems),
                        problems)

    def test_unknown_origin_counts_as_fork(self):
        pr_data = self.gate_data()
        del pr_data['isCrossRepository']
        self.assertTrue(any('another repository' in problem
                            for problem in ship.gate_problems(pr_data)))

    def test_protected_or_base_head_refused(self):
        for name in ('experimental', 'main', 'master', None):
            problems = ship.gate_problems(self.gate_data(headRefName=name))
            self.assertTrue(any('protected or the same as the base' in problem
                                for problem in problems), (name, problems))
        problems = ship.gate_problems(
            self.gate_data(headRefName='release', baseRefName='release'))
        self.assertTrue(any('same as the base' in problem
                            for problem in problems))

    def test_not_open_is_the_only_problem(self):
        problems = ship.gate_problems(
            self.gate_data(state='MERGED', mergeStateStatus='UNKNOWN'))
        self.assertEqual(problems, ['state is MERGED, not OPEN'])

    def test_draft(self):
        self.assertTrue(ship.gate_problems(self.gate_data(isDraft=True)))

    def test_missing_or_empty_head_oid_refused(self):
        self.assertEqual(ship.gate_problems(self.gate_data(headRefOid='a' * 40)),
                         [])
        for oid in ('', None):
            problems = ship.gate_problems(self.gate_data(headRefOid=oid))
            self.assertIn('no headRefOid to pin the merge to', problems)

    def test_method_is_always_merge(self):
        self.assertEqual(ship.METHOD, '--merge')


class ReadyTest(Base):
    def test_ready(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('ready', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('merge method: --merge', result.stdout)
        self.assertIn(f'head: {oid}', result.stdout)
        self.assertIn(f'scripts/ship.py land 7 --head {oid}', result.stdout)
        self.assertIn('READY', result.stdout)
        self.assertIn('gh pr checks 7 --watch --interval 20', self.calls())

    def test_red_checks_not_ready(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), checks_rc=1)
        result = self.ship('ready', '7')
        self.assertEqual(result.returncode, 1)
        self.assertIn('NOT READY', result.stdout)
        self.assertIn('gh pr checks exited 1', result.stdout)

    def test_unknown_is_reread(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid, mergeStateStatus='UNKNOWN'),
                       status_seq=['UNKNOWN', 'UNKNOWN', 'CLEAN'])
        result = self.ship('ready', '7')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(sum('pr view' in call for call in self.calls()), 3)

    def test_stacked_prs_unlistable_noted(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), list_rc=1)
        result = self.ship('ready', '7')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('gh could not list the PRs based on feat/x',
                      result.stdout)

    def test_stacked_child_noted(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), children={'feat/x': [9]})
        result = self.ship('ready', '7')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('#9 are based on feat/x', result.stdout)


class LandTest(Base):
    def merges(self):
        return [call for call in self.calls()
                if call.startswith('gh pr merge')]

    def test_single_checkout(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.merges(),
                         [f'gh pr merge 7 --merge --match-head-commit {oid}'])
        self.assertNotIn('--delete-branch', self.log.read_text())
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'experimental')
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), oid)  # pulled
        self.assertNotIn('feat/x', self.branches())

    def test_head_moved_since_ready_is_refused(self):
        # ready showed `shown`; a push then moved the PR head to `pushed`.
        # land must refuse, because the user has not seen that commit.
        shown = self.feature(self.repo)
        commit(self.repo, 'late')
        git(self.repo, 'push', '-q', 'origin', 'feat/x')
        pushed = git(self.repo, 'rev-parse', 'HEAD')
        self.set_state(self.pr('feat/x', pushed))
        result = self.ship('land', '7', '--head', shown)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f'the PR head is now {pushed}', result.stdout)
        self.assertEqual(self.merges(), [])
        self.assertTrue(self.remote_has('feat/x'))

    def test_land_requires_the_shown_head(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid))
        result = self.raw('land', '7')
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn('--head', result.stderr)
        self.assertEqual(self.merges(), [])

    def test_empty_head_oid_merges_nothing(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', ''))
        result = self.ship('land', '7', '--head', '')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(self.merges(), [])
        self.assertTrue(self.remote_has('feat/x'))
        self.assertIn('feat/x', self.branches())
        del oid

    def test_suffix_named_branch_and_same_named_tag_untouched(self):
        # The head is `x`; GitHub already deleted refs/heads/x. origin still
        # has refs/heads/feat/x (another branch) and a tag `x`: neither may
        # be read as the head branch, nor deleted.
        oid = self.feature(self.repo, name='x')
        git(self.repo, 'push', '-q', 'origin', 'experimental:refs/heads/feat/x')
        git(self.repo, 'push', '-q', 'origin', 'experimental:refs/tags/x')
        self.set_state(self.pr('x', oid))
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('--delete', result.stdout)
        self.assertTrue(self.remote_has('feat/x'))
        self.assertEqual(subprocess.run(
            ['git', '-C', str(self.origin), 'rev-parse', '-q', '--verify',
             'refs/tags/x'], capture_output=True, env=ENV).returncode, 0)

    def test_failed_fetch_lists_the_deletions_left(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), keep_remote=True)
        git(self.repo, 'config', 'remote.origin.fetch', 'nonsense')
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('FAILED: git fetch origin', result.stdout)
        self.assertIn('then: git branch -d feat/x', result.stdout)
        self.assertIn('git push origin --delete refs/heads/feat/x',
                      result.stdout)

    def test_unrelated_checkout_is_not_switched(self):
        # experimental is checked out nowhere; land runs from a worktree on another
        # task's branch. That worktree must stay on its branch.
        oid = self.feature(self.repo)
        git(self.repo, 'switch', '-q', '--detach')
        other = self.t / 'other'
        git(self.repo, 'worktree', 'add', '-q', str(other), '-b',
            'feat/other', 'origin/experimental')
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7', cwd=other)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(git(other, 'branch', '--show-current'), 'feat/other')
        self.assertIn('not switched', result.stdout)
        self.assertNotIn('feat/x', self.branches())

    def test_head_held_by_main_checkout_advice(self):
        # Run from a linked worktree on experimental while the main checkout holds
        # the head: the advice must not be to remove the main checkout.
        oid = self.feature(self.repo)
        wt = self.t / 'wt'
        git(self.repo, 'worktree', 'add', '-q', str(wt), 'experimental')
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7', cwd=wt)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn(f'git worktree remove {self.repo}', result.stdout)
        self.assertIn('in the main checkout', result.stdout)
        self.assertIn('feat/x', self.branches())

    def test_several_commits_still_merge(self):
        oid = self.feature(self.repo, commit_count=3)
        self.set_state(self.pr('feat/x', oid, commit_count=3))
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.merges(),
                         [f'gh pr merge 7 --merge --match-head-commit {oid}'])

    def test_leftover_remote_deleted(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), keep_remote=True)
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('$ git push origin --delete refs/heads/feat/x',
                      result.stdout)
        self.assertFalse(self.remote_has('feat/x'))

    def test_remote_kept_while_a_pr_is_stacked_on_it(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), keep_remote=True,
                       children={'feat/x': [9, 11]})
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('gh pr list --base feat/x --state open --json number',
                      self.calls())
        self.assertIn('origin/feat/x left: open PR(s) #9, #11', result.stdout)
        self.assertNotIn('$ git push origin --delete', result.stdout)
        self.assertTrue(self.remote_has('feat/x'))
        self.assertNotIn('feat/x', self.branches())  # local one still goes

    def test_remote_kept_when_gh_cannot_list_stacked_prs(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), keep_remote=True, list_rc=1)
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('gh could not list', result.stdout)
        self.assertTrue(self.remote_has('feat/x'))

    def racing_delete(self, really_delete):
        """origin's pre-receive hook: a branch delete fails; with
        really_delete the ref is gone anyway -- the repo's own
        delete-on-merge winning the race between ls-remote and the push."""
        hook = self.origin / 'hooks' / 'pre-receive'
        rm = ('rm -f "refs/heads/${ref#refs/heads/}"' if really_delete
              else ':')
        hook.write_text('#!/bin/sh\nwhile read old new ref; do\n'
                        '  case $new in 0000000000000000000000000000000000000000)'
                        f' {rm}; exit 1;; esac\ndone\n')
        hook.chmod(0o755)

    def test_remote_delete_race_is_done(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), keep_remote=True)
        self.racing_delete(really_delete=True)
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('goal already holds', result.stdout)
        self.assertFalse(self.remote_has('feat/x'))

    def test_remote_delete_failure_still_fails(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), keep_remote=True)
        self.racing_delete(really_delete=False)
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('FAILED: git push origin --delete refs/heads/feat/x',
                      result.stdout)
        self.assertTrue(self.remote_has('feat/x'))

    def linked_pr(self):
        """A linked worktree on feat/x with one pushed commit; the shared
        checkout holds experimental. Returns (worktree, PR head)."""
        wt = self.t / 'wt'
        git(self.repo, 'worktree', 'add', '-q', str(wt), '-b', 'feat/x',
            'origin/experimental')
        commit(wt, 'f0')
        git(wt, 'push', '-qu', 'origin', 'feat/x')
        oid = git(wt, 'rev-parse', 'HEAD')
        self.set_state(self.pr('feat/x', oid))
        return wt, oid

    def test_linked_worktree(self):
        # experimental is checked out in the clean shared checkout; the agent is in
        # a linked worktree on the PR branch. The shared checkout is
        # fast-forwarded; the linked one detaches; the branch goes.
        wt, oid = self.linked_pr()
        result = self.ship('land', '7', cwd=wt)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('merge --ff-only', result.stdout)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), oid)
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'experimental')
        self.assertEqual(git(wt, 'branch', '--show-current'), '')  # detached
        self.assertEqual(git(wt, 'rev-parse', 'HEAD'), oid)
        self.assertNotIn('feat/x', self.branches())

    def test_a_dirty_shared_checkout_is_not_moved(self):
        wt, _ = self.linked_pr()
        before = git(self.repo, 'rev-parse', 'HEAD')
        (self.repo / 'untracked-note').write_text("someone's work\n")
        result = self.ship('land', '7', cwd=wt)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('has uncommitted changes; not moved', result.stdout)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), before)
        self.assertTrue((self.repo / 'untracked-note').exists())
        self.assertNotIn('feat/x', self.branches())

    def test_a_diverged_shared_checkout_is_not_moved(self):
        wt, _ = self.linked_pr()
        commit(self.repo, 'local-only')
        before = git(self.repo, 'rev-parse', 'HEAD')
        result = self.ship('land', '7', cwd=wt)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('is not a fast-forward', result.stdout)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), before)
        self.assertNotIn('feat/x', self.branches())

    def test_main_checkout_is_never_detached(self):
        # The PR branch is checked out in the main checkout while experimental is
        # held by a linked worktree: the main checkout stays on the branch.
        oid = self.feature(self.repo)
        other = self.t / 'other'
        git(self.repo, 'worktree', 'add', '-q', str(other), 'experimental')
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('is checked out in the main checkout', result.stdout)
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'feat/x')
        self.assertIn('feat/x', self.branches())

    def test_branch_held_by_another_worktree_is_left(self):
        oid = self.feature(self.repo)
        git(self.repo, 'switch', '-q', 'experimental')
        other = self.t / 'other'
        git(self.repo, 'worktree', 'add', '-q', str(other), 'feat/x')
        here = self.t / 'here'
        git(self.repo, 'worktree', 'add', '-q', '--detach', str(here))
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7', cwd=here)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f'git worktree remove {other}', result.stdout)
        self.assertIn('feat/x', self.branches())

    def test_gate_refusal_merges_nothing(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid, mergeStateStatus='BLOCKED'))
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 1)
        self.assertIn('refusing', result.stdout)
        self.assertEqual(self.merges(), [])

    def test_other_base_refused(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid, baseRefName='release'))
        self.assertEqual(self.ship('land', '7').returncode, 1)
        self.assertEqual(self.merges(), [])

    def test_fork_or_protected_head_merges_and_deletes_nothing(self):
        # a head named like a protected branch must never reach the delete
        for index, over in enumerate((dict(headRefName='main'),
                                      dict(headRefName='master'),
                                      dict(isCrossRepository=True))):
            with self.subTest(over=over):
                self.log.write_text('')
                oid = self.feature(self.repo, name=f'feat/x{index}')
                pr_data = self.pr(f'feat/x{index}', oid)
                pr_data.update(over)
                self.set_state(pr_data)
                result = self.ship('land', '7')
                self.assertEqual(result.returncode, 1,
                                 result.stdout + result.stderr)
                joined = '\n'.join(self.calls())
                self.assertNotIn('pr merge', joined)
                self.assertNotIn('--delete', joined + result.stdout)
                git(self.repo, 'switch', '-q', 'experimental')
        self.assertTrue(self.remote_has('experimental'))

    def test_local_branch_at_another_tip_is_not_force_deleted(self):
        oid = self.feature(self.repo)
        commit(self.repo, 'extra')  # local work the merged PR head lacks
        git(self.repo, 'switch', '-q', 'experimental')
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7')
        self.assertIn('git branch -d feat/x', result.stdout)
        self.assertIn('feat/x', self.branches())  # never -D'd

    def test_failed_merge_deletes_nothing(self):
        oid = self.feature(self.repo)
        self.set_state(self.pr('feat/x', oid), merge_rc=1)
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 1)
        self.assertIn('nothing deleted', result.stdout)
        self.assertIn('feat/x', self.branches())
        self.assertTrue(self.remote_has('feat/x'))

    def test_failed_step_stops_and_lists_rest(self):
        oid = self.feature(self.repo)
        git(self.repo, 'switch', '-q', 'experimental')
        git(self.repo, 'branch', '--unset-upstream')  # pull --ff-only fails
        git(self.repo, 'switch', '-q', 'feat/x')
        self.set_state(self.pr('feat/x', oid))
        result = self.ship('land', '7')
        self.assertEqual(result.returncode, 1)
        self.assertIn('FAILED: git pull --ff-only', result.stdout)
        self.assertIn('feat/x', self.branches())


class PrTest(Base):
    GOOD = ('🤖 Generated by an LLM agent\n\n## What changed\n\nx\n\n'
            '## Why\n\ny\n')

    def body(self, text=None):
        path = self.t / 'body.md'
        path.write_text(self.GOOD if text is None else text)
        return str(path)

    def local_feature(self, commit_count=1):
        git(self.repo, 'switch', '-qc', 'feat/p', 'origin/experimental')
        for index in range(commit_count):
            commit(self.repo, f'p{index}')

    def creates(self):
        return [call for call in self.calls()
                if call.startswith('gh pr create')]

    def test_pushes_and_opens(self):
        self.set_state({})
        self.local_feature()
        result = self.ship('pr', self.body())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.remote_has('feat/p'))
        self.assertEqual(git(self.repo, 'rev-parse', '--abbrev-ref', '@{u}'),
                         'origin/feat/p')
        self.assertEqual(self.creates(), [
            'gh pr create --base experimental --head feat/p --title add p0'
            f" --body-file {self.t / 'body.md'}"])

    def test_several_commits_need_title(self):
        self.set_state({})
        self.local_feature(commit_count=2)
        result = self.ship('pr', self.body())
        self.assertEqual(result.returncode, 1)
        self.assertIn('pass --title', result.stderr)
        self.assertEqual(self.creates(), [])
        result = self.ship('pr', self.body(), '--title', 'feat: two')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('--title feat: two', self.creates()[0])

    def test_protected_branch_refused(self):
        self.set_state({})
        result = self.ship('pr', self.body())  # on experimental
        self.assertEqual(result.returncode, 1)
        self.assertIn('refusing on experimental', result.stderr)
        self.assertEqual(self.creates(), [])

    def test_disclosure_required_at_top(self):
        self.set_state({})
        self.local_feature()
        no_top = self.GOOD.split('\n', 2)[2]
        # the template's own comment mentions the line; it doesn't count
        in_comment = '<!-- 🤖 Generated by an LLM agent -->\n' + no_top
        only_bottom = no_top + '\n🤖 Generated by an LLM agent\n'
        for text in (no_top, in_comment, only_bottom):
            result = self.ship('pr', self.body(text))
            self.assertEqual(result.returncode, 1, text)
            self.assertIn('lacks the LLM disclosure', result.stdout)
        self.assertEqual(self.creates(), [])
        self.assertFalse(self.remote_has('feat/p'))  # nothing pushed either

    def test_face_in_body_refused(self):
        self.set_state({})
        self.local_feature()
        result = self.ship('pr', self.body(self.GOOD + '\nall done ^_^\n'))
        self.assertEqual(result.returncode, 1)
        self.assertIn('kaomoji or text faces', result.stdout)
        self.assertIn('^_^', result.stdout)
        self.assertEqual(self.creates(), [])
        self.assertFalse(self.remote_has('feat/p'))  # nothing pushed either

    def test_wrapped_body_refused(self):
        self.set_state({})
        self.local_feature()
        wrapped = self.body(self.GOOD + '\nOne sentence\nover two lines.\n')
        for extra in ([], ['--edit', '12']):
            result = self.ship('pr', wrapped, *extra)
            self.assertEqual(result.returncode, 1)
            self.assertIn('line 11: One sentence', result.stdout)
        self.assertEqual(self.calls(), [])
        self.assertFalse(self.remote_has('feat/p'))

    def test_template_disclosure_line_is_the_one_checked(self):
        template = (ROOT / '.github' / 'pull_request_template.md').read_text()
        self.assertIn(ship.check_disclosure.DISCLOSURE_TEXT, template)

    def test_edit(self):
        self.set_state({})
        result = self.ship('pr', self.body(), '--edit', '12')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [
            f"gh pr edit 12 --body-file {self.t / 'body.md'}"])


class ReleaseTest(Base):
    def notes(self, text='## New\n\n- One item on one line.\n'):
        path = self.t / 'notes.md'
        path.write_text(text)
        return str(path)

    def test_create(self):
        self.set_state({})
        result = self.ship('release', 'v0.4.0', self.notes())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [
            'gh release create v0.4.0 --verify-tag --title factcheck 0.4.0'
            f" --notes-file {self.t / 'notes.md'}"])

    def test_edit_keeps_the_title(self):
        self.set_state({})
        result = self.ship('release', 'v0.4.0', self.notes(), '--edit')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [
            f"gh release edit v0.4.0 --notes-file {self.t / 'notes.md'}"])

    def test_wrapped_notes_and_faces_refused(self):
        self.set_state({})
        for text, message in (('- One item\n  over two lines.\n',
                               'line 1: - One item'),
                              ('all done ^_^\n', '^_^')):
            for extra in ([], ['--edit']):
                result = self.ship('release', 'v0.4.0', self.notes(text),
                                   *extra)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stdout)
        self.assertEqual(self.calls(), [])

    def test_gh_failure_is_the_exit_status(self):
        self.set_state({}, release_rc=4)
        result = self.ship('release', 'v0.4.0', self.notes())
        self.assertEqual(result.returncode, 4)


class CommitTest(Base):
    MSG = 'feat: a thing\n\nBody with `backticks` and $(not run).\n'

    def setUp(self):
        super().setUp()
        git(self.repo, 'switch', '-qc', 'feat/c')
        (self.repo / 'a').write_text('a\n')
        (self.repo / 'b').write_text('b\n')
        git(self.repo, 'add', 'a', 'b')

    def last(self):
        return git(self.repo, 'log', '-1', '--format=%B')

    def committed(self):
        return git(self.repo, 'show', '--name-only', '--format=',
                   'HEAD').split()

    def test_trailer_appended_and_pathspec_honoured(self):
        result = self.ship('commit', '--', 'a', stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ['a'])  # b stays staged
        self.assertIn('b', git(self.repo, 'diff', '--cached', '--name-only'))
        body = self.last()
        self.assertIn('`backticks` and $(not run)', body)
        self.assertTrue(body.endswith('\n\nCo-Authored-By: Claude'), body)

    def test_body_line_starting_with_trailer_key_still_gets_trailer(self):
        msg = ('docs: trailers\n\nCo-authored-by: lines are checked in CI'
               ' over a PR\'s own commits.\nThe rest of the body.\n')
        result = self.ship('commit', 'a', stdin=msg)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.last().endswith('\n\nCo-Authored-By: Claude'),
                        self.last())

    def test_agent_flag(self):
        result = self.ship('commit', '--agent', 'ZCode', 'a', stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.last().endswith('Co-Authored-By: ZCode'))

    def test_existing_trailer_kept(self):
        msg = self.MSG + '\nCo-authored-by: opencode\n'
        result = self.ship('commit', 'a', stdin=msg)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.last().lower().count('co-authored-by'), 1)
        self.assertNotIn('warning', result.stderr)

    def test_model_and_email_claude_trailer_made_canonical(self):
        msg = (self.MSG
               + '\nCo-Authored-By: Claude Opus 5 <noreply@anthropic.com>\n')
        result = self.ship('commit', 'a', stdin=msg)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('rewrote the Claude trailer', result.stderr)
        self.assertTrue(self.last().endswith('\n\nCo-Authored-By: Claude'),
                        self.last())
        self.assertEqual(self.last().lower().count('co-authored-by'), 1)

    def test_other_agent_with_email_warns(self):
        msg = self.MSG + '\nCo-Authored-By: ZCode <z@example.invalid>\n'
        result = self.ship('commit', 'a', stdin=msg)
        self.assertEqual(result.returncode, 0)
        self.assertIn('warning', result.stderr)

    def test_joins_existing_trailer_block(self):
        msg = 'fix: y\n\nwhy.\n\nFixes: #12\n'
        self.assertEqual(ship.with_trailer(msg, 'Claude'),
                         'fix: y\n\nwhy.\n\nFixes: #12\n'
                         'Co-Authored-By: Claude\n')
        self.assertEqual(ship.with_trailer('docs: z\n', 'Claude'),
                         'docs: z\n\nCo-Authored-By: Claude\n')

    def test_no_paths_refused(self):
        result = self.ship('commit', stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn('at least one path', result.stderr)
        result = self.ship('commit', '--', stdin=self.MSG)
        self.assertEqual(result.returncode, 1)

    def test_empty_message_refused(self):
        result = self.ship('commit', 'a', stdin='  \n')
        self.assertEqual(result.returncode, 1)
        self.assertIn('empty', result.stderr)

    def test_protected_branches_refused(self):
        for branch_name in ('experimental', 'main', 'master'):
            git(self.repo, 'switch', '-qC', branch_name)
            result = self.ship('commit', 'a', stdin=self.MSG)
            self.assertEqual(result.returncode, 1, branch_name)
            self.assertIn(f'refusing to commit on {branch_name}',
                          result.stderr)

    def _commit_only(self, *paths):
        git(self.repo, 'commit', '-qm', 'setup', '--', *paths)

    def test_symlink_replaced_by_directory_refused(self):
        os.symlink('a', self.repo / 'l')
        git(self.repo, 'add', 'l')
        self._commit_only('l')
        head = git(self.repo, 'rev-parse', 'HEAD')
        (self.repo / 'l').unlink()
        (self.repo / 'l').mkdir()
        (self.repo / 'l' / 'f').write_text('x\n')
        result = self.ship('commit', '--', 'l', stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn('changed type', result.stderr)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), head)

    def test_trailing_slash_on_ordinary_directory_commits(self):
        (self.repo / 'd').mkdir()
        (self.repo / 'd' / 'f').write_text('x\n')
        git(self.repo, 'add', 'd')
        self._commit_only('d')
        (self.repo / 'd' / 'f').write_text('y\n')
        result = self.ship('commit', '--', 'd/', stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ['d/f'])

    def test_detached_head_refused(self):
        git(self.repo, 'switch', '-q', '--detach')
        result = self.ship('commit', 'a', stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn('detached HEAD', result.stderr)


class EachTest(Base):
    # The stand-in check: fails at any commit whose tree has a file `bad`.
    CHECK = f'{sys.executable} -c "import os,sys; sys.exit(os.path.exists(\'bad\'))"'

    def setUp(self):
        super().setUp()
        git(self.repo, 'switch', '-qc', 'feat/e')
        commit(self.repo, 'one')
        commit(self.repo, 'bad')
        (self.repo / 'bad').unlink()
        git(self.repo, 'commit', '-qam', 'remove bad')

    def test_one_line_per_commit_and_failure_marked(self):
        result = self.ship('each', '--cmd', self.CHECK)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        lines = [line.split()[0] + ' ' + line.split(None, 2)[2]
                 for line in result.stdout.splitlines()
                 if line.startswith(('ok', 'FAIL'))]
        self.assertEqual(lines, ['ok add one', 'FAIL add bad',
                                 'ok remove bad'])
        self.assertIn('2/3 commit(s) green', result.stdout)
        self.assertEqual(self.worktree_count(), 1)

    def test_all_green_and_range(self):
        result = self.ship('each', 'HEAD~1..HEAD', '--cmd', self.CHECK)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('1/1 commit(s) green', result.stdout)
        self.assertEqual(self.worktree_count(), 1)

    def test_empty_and_bad_range(self):
        result = self.ship('each', 'HEAD..HEAD', '--cmd', self.CHECK)
        self.assertEqual(result.returncode, 1)
        self.assertIn('nothing checked', result.stdout)
        result = self.ship('each', 'nope..HEAD', '--cmd', self.CHECK)
        self.assertEqual(result.returncode, 2)

    def test_sigterm_cleans_up(self):
        marker = self.t / 'started'
        cmd = (f'{sys.executable} -c "import pathlib,time;'
               f" pathlib.Path('{marker}').touch(); time.sleep(60)\"")
        proc = subprocess.Popen([sys.executable, str(SHIP), 'each',
                                 'HEAD~1..HEAD', '--cmd', cmd],
                                cwd=self.repo, env=self.env,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        deadline = time.monotonic() + 20
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(marker.exists(), 'check never started')
        self.assertEqual(self.worktree_count(), 2)
        proc.send_signal(signal.SIGTERM)
        proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 128 + signal.SIGTERM)
        self.assertEqual(self.worktree_count(), 1)


if __name__ == '__main__':
    unittest.main()

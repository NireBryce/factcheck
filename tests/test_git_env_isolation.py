"""The suite run from inside a git hook leaves the hook's repo alone.
A hook exports GIT_DIR and friends; with them set, the fix-refs and rules
fixtures (`git init`, `git config user.*`, `git commit` in a temp dir)
still leave that repo's config, branches and index unchanged."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .helpers import isolate_git_config, strip_inherited_git_env

ROOT = Path(__file__).resolve().parent.parent


class Strip(unittest.TestCase):
    def test_removes_repo_local_vars_and_numbered_config_pairs(self):
        env = {'GIT_DIR': '/x/.git', 'GIT_INDEX_FILE': '/x/index',
               'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'user.name',
               'GIT_CONFIG_VALUE_0': 'v', 'GIT_AUTHOR_NAME': 'kept',
               'PATH': '/bin'}
        removed = strip_inherited_git_env(env)
        self.assertEqual(set(env), {'GIT_AUTHOR_NAME', 'PATH'})
        self.assertEqual(set(removed), {
            'GIT_DIR', 'GIT_INDEX_FILE', 'GIT_CONFIG_COUNT',
            'GIT_CONFIG_KEY_0', 'GIT_CONFIG_VALUE_0'})

    def test_this_process_has_none_left(self):
        self.assertNotIn('GIT_DIR', os.environ)
        self.assertNotIn('GIT_INDEX_FILE', os.environ)


class UserConfig(unittest.TestCase):
    def test_isolate_sets_both_and_reports_what_it_replaced(self):
        env = {'GIT_CONFIG_GLOBAL': '/home/u/.gitconfig', 'PATH': '/bin'}
        replaced = isolate_git_config(env)
        self.assertEqual(env, {'GIT_CONFIG_GLOBAL': os.devnull,
                               'GIT_CONFIG_NOSYSTEM': '1', 'PATH': '/bin'})
        self.assertEqual(replaced, {'GIT_CONFIG_GLOBAL': '/home/u/.gitconfig',
                                    'GIT_CONFIG_NOSYSTEM': None})

    def test_committing_suites_ignore_a_signing_global_config(self):
        # A global config that signs every commit with a program that
        # always fails: any fixture commit that read it would fail.
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'gitconfig'
            config.write_text('[commit]\n\tgpgsign = true\n'
                              '[gpg]\n\tprogram = false\n')
            env = dict(os.environ, GIT_CONFIG_GLOBAL=str(config))
            env.pop('GIT_CONFIG_NOSYSTEM', None)
            result = subprocess.run(
                [sys.executable, '-m', 'unittest', 'tests.test_history',
                 'tests.test_stress', 'tests.test_drift'],
                cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])


class HookShapedRun(unittest.TestCase):
    """Runs the git-writing fixture suites as a hook would, aimed at a
    scratch repo standing in for the real one, and checks it after."""

    def test_scratch_repo_is_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'victim'
            env = {key: value for key, value in os.environ.items()
                   if not key.startswith('GIT_')}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
            subprocess.run(['git', 'init', '-q', str(repo)], env=env,
                           check=True)
            gitdir = repo / '.git'
            before = ((gitdir / 'config').read_text(),
                      sorted(ref.name
                             for ref in (gitdir / 'refs/heads').iterdir()),
                      (gitdir / 'index').exists())
            hook_env = dict(env, GIT_DIR=str(gitdir),
                            GIT_INDEX_FILE=str(gitdir / 'index'))
            result = subprocess.run(
                [sys.executable, '-m', 'unittest', 'tests.test_fixrefs',
                 'tests.test_rules'], cwd=ROOT, env=hook_env,
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr[-2000:])
            after = ((gitdir / 'config').read_text(),
                     sorted(ref.name
                            for ref in (gitdir / 'refs/heads').iterdir()),
                     (gitdir / 'index').exists())
            self.assertEqual(after, before)


if __name__ == '__main__':
    unittest.main()

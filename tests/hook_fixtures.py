"""Shared plumbing for the hook fixture tests (test_hooks*.py): the
environment a hook runs in, helpers that run a hook against synthetic stdin
JSON, throwaway git repos, and the GuardCase base class.

Each test_hooks*.py file imports from here instead of defining its own, so
the files can run in separate processes (tests/run_parallel.py) and share
one implementation. A file that uses `neutral_dir` imports
`tearDownModule` too, which removes that directory when the file's tests end.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

REPO = pathlib.Path(__file__).resolve().parents[1]
HOOKS = REPO / '.agents' / 'hooks'
SETTINGS = REPO / '.agents' / 'settings.json'
HOOK_REF = r'\.agents/hooks/[\w-]+\.sh'
GIT_GUARD = HOOKS / 'git-guard-pretooluse.sh'
UNTRUSTED = HOOKS / 'untrusted-output-posttooluse.sh'
SESSION_START = HOOKS / 'session-start.sh'

JQ = shutil.which('jq')
NO_JQ = ('jq not on PATH: the guard hooks are UNTESTED in this run '
         "(they can't read their input without it either; CI's "
         'ubuntu-latest has jq)')
if not JQ:
    print(f'\nWARNING: {NO_JQ}', file=sys.stderr)
needs_jq = unittest.skipUnless(JQ, NO_JQ)

# Every git the fixtures and hooks run ignores the developer's global and
# system config (a signing setup would fail every commit) and commits as a
# fixed identity. Passed per process, never written into os.environ.
GIT_ENV = {
    'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t',
    'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t',
}


def hook_env(**extra):
    """The environment a hook runs in: no CLAUDE_PROJECT_DIR from whatever
    harness ran this suite (the hook's rule about commits on main reads
    it), unless a test sets one."""
    env = {key: value for key, value in os.environ.items() if key != 'CLAUDE_PROJECT_DIR'}
    env.update(GIT_ENV)
    env.update({key: str(value) for key, value in extra.items()})
    return env


def run_hook_raw(script, payload, env=None, cwd=None):
    """Run a hook; return (returncode, stdout text)."""
    proc = subprocess.run(
        ['bash', str(script)], input=json.dumps(payload).encode(),
        capture_output=True, timeout=60, env=env or hook_env(), cwd=cwd)
    return proc.returncode, proc.stdout.decode()


def run_guard(script, payload, env=None):
    """Run a hook; return parsed stdout JSON or None. A non-zero exit fails
    the calling test, because a guard that exits with an error blocks
    nothing."""
    proc = subprocess.run(
        ['bash', str(script)], input=json.dumps(payload).encode(),
        capture_output=True, timeout=60, env=env or hook_env())
    if proc.returncode != 0:
        raise AssertionError(
            f'{script.name} exited {proc.returncode}. stderr:\n'
            f"{proc.stderr.decode(errors='replace')}")
    out = proc.stdout.decode()
    return json.loads(out) if out.strip() else None


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], check=True,
                          capture_output=True, text=True,
                          env=hook_env()).stdout


def make_repo(prefix='hook-repo-'):
    """A throwaway git repo on `main` with one commit; caller removes it."""
    repo = pathlib.Path(tempfile.mkdtemp(prefix=prefix)).resolve()
    git(repo, '-c', 'init.defaultBranch=main', 'init', '-q')
    (repo / 'tracked.txt').write_text('a\n')
    git(repo, 'add', 'tracked.txt')
    git(repo, 'commit', '-q', '-m', 'init')
    return repo


_NEUTRAL = None


def neutral_dir():
    """A directory outside any repo: the default cwd for commands whose
    verdict doesn't depend on repo state, so no test reads this checkout's
    branch or tree."""
    global _NEUTRAL
    if _NEUTRAL is None:
        _NEUTRAL = tempfile.mkdtemp(prefix='hook-neutral-')
    return _NEUTRAL


def tearDownModule():
    if _NEUTRAL:
        shutil.rmtree(_NEUTRAL, ignore_errors=True)


def bash_payload(command, cwd=None):
    return {'tool_name': 'Bash', 'tool_input': {'command': command},
            'cwd': str(cwd or neutral_dir())}


def decision(out):
    return (out or {}).get('hookSpecificOutput', {}).get('permissionDecision')


class GuardCase(unittest.TestCase):
    """assertX runs one command; assertAllX runs several in parallel (each
    hook run is a few hundred ms of bash, grep and git) and checks each."""

    def repo(self):
        repo = make_repo('git-guard-')
        self.addCleanup(shutil.rmtree, repo, ignore_errors=True)
        return repo

    def check(self, want, script, command, out, needle):
        if want is None:
            self.assertIsNone(out, f'{script.name} said something about '
                              f'{command!r}: {out}')
            return out
        if want == 'pass':
            self.assertIsNone(decision(out),
                              f'{script.name} flagged a command that should '
                              f'pass: {command!r}\nstdout was: {out}')
            return out
        self.assertEqual(decision(out), want,
                         f'{script.name} did not {want} on: {command!r}\n'
                         f'stdout was: {out}')
        hso = out['hookSpecificOutput']
        # The human sees systemMessage; the model sees additionalContext.
        self.assertTrue(out.get('systemMessage'), command)
        self.assertTrue(hso.get('additionalContext'), command)
        if needle:
            self.assertIn(needle, hso.get('permissionDecisionReason', ''),
                          command)
        return out

    def check_all(self, want, script, commands, needle=None, cwd=None,
                  env=None):
        with ThreadPoolExecutor(max_workers=8) as pool:
            outs = list(pool.map(
                lambda command: run_guard(script, bash_payload(command, cwd), env),
                commands))
        for command, out in zip(commands, outs):
            self.check(want, script, command, out, needle)

    def assertAsk(self, script, command, needle=None, cwd=None, env=None):
        out = run_guard(script, bash_payload(command, cwd), env)
        return self.check('ask', script, command, out, needle)

    def assertDeny(self, script, command, needle=None, cwd=None, env=None):
        out = run_guard(script, bash_payload(command, cwd), env)
        return self.check('deny', script, command, out, needle)

    def assertPass(self, script, command, cwd=None, env=None):
        out = run_guard(script, bash_payload(command, cwd), env)
        return self.check('pass', script, command, out, None)

    def assertSilent(self, script, command, cwd=None, env=None):
        out = run_guard(script, bash_payload(command, cwd), env)
        return self.check(None, script, command, out, None)

    def assertAllAsk(self, script, commands, needle=None, cwd=None, env=None):
        self.check_all('ask', script, commands, needle, cwd, env)

    def assertAllDeny(self, script, commands, needle=None, cwd=None,
                      env=None):
        self.check_all('deny', script, commands, needle, cwd, env)

    def assertAllPass(self, script, commands, cwd=None, env=None):
        self.check_all('pass', script, commands, None, cwd, env)

    def assertAllSilent(self, script, commands, cwd=None, env=None):
        self.check_all(None, script, commands, None, cwd, env)

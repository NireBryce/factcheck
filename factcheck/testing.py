"""Helpers for testing a check: factcheck's own suite and consumers'
plugin tests use the same ones, so a plugin test exercises the real
`Finding`, `@check` and `Config` instead of stubs that can drift.

    import pathlib
    from factcheck.testing import Tree, run_check

    # tests/ sits beside plugins/ in the consuming repo.
    PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins/roster.py'

    class MyRosterTest(Tree):
        def test_missing_host_is_found(self):
            self.write('docs/hosts.md', '# Hosts\\n')
            found = run_check('my-roster', self.root,
                              {'plugins': {'load': [str(PLUGIN)]}})
            self.assertEqual([item.tag for item in found], ['MY TAG'])

The plugin path is absolute because the temp tree holds only what the
test writes; a relative path resolves against that tree.

Stdlib only, like the rest of the package, so a test runs under a bare
`python3` with this package on `PYTHONPATH`.
"""
import os
import pathlib
import re
import tempfile
import unittest

from . import checks  # noqa: F401  (registers the built-in checks)
from . import plugins, registry
from .config import Config

# What `git rev-parse --local-env-vars` prints (git 2.43): the variables
# that tie a git process to one repository. A git hook exports them, so a
# test run inside one (pre-push runs the suite) would point every `git -C
# <tmp>` at the hook's repo instead of the test's: its `git config` lands
# in that repo's shared config and its `git commit` on its branch.
REPO_LOCAL_GIT_ENV = (
    'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_CONFIG', 'GIT_CONFIG_PARAMETERS',
    'GIT_CONFIG_COUNT', 'GIT_OBJECT_DIRECTORY', 'GIT_DIR', 'GIT_WORK_TREE',
    'GIT_IMPLICIT_WORK_TREE', 'GIT_GRAFT_FILE', 'GIT_INDEX_FILE',
    'GIT_NO_REPLACE_OBJECTS', 'GIT_REPLACE_REF_BASE', 'GIT_PREFIX',
    'GIT_SHALLOW_FILE', 'GIT_COMMON_DIR')
CONFIG_PAIR = re.compile(r'^GIT_CONFIG_(KEY|VALUE)_\d+$')


def strip_inherited_git_env(environ=os.environ):
    """Removes the repo-local git variables (and GIT_CONFIG_COUNT's
    numbered KEY/VALUE pairs) from `environ`; returns what it removed.
    Call it once before tests that run git, so none of them runs git
    against a repo it didn't create."""
    removed = {}
    for name in list(environ):
        if name in REPO_LOCAL_GIT_ENV or CONFIG_PAIR.match(name):
            removed[name] = environ.pop(name)
    return removed


def make_config(root, data=None):
    """The `Config` a check receives, from a dict shaped like the parsed
    config file."""
    return Config(pathlib.Path(root), data or {})


def run_check(name, root, config=None):
    """Runs the registered check `name` against `root` and returns its
    findings as a list. `config` is a dict (as the config file parses to),
    a `Config`, or None for an empty one. Plugins the config lists under
    `[plugins] load` are loaded first, relative to `root`, as the CLI
    loads them. A check's result is validated as the CLI validates it, so
    a check that returns something other than Findings fails the test the
    same way it would fail a run. Capabilities (`needs`) are not checked:
    the test decides what its environment provides."""
    from .cli import _findings_of
    root = pathlib.Path(root)
    cfg = config if isinstance(config, Config) else make_config(root, config)
    plugins.load(cfg)
    if name not in registry.CHECKS:
        raise KeyError(f'no check named {name!r}; registered: '
                       + ', '.join(registry.names()))
    entry = registry.CHECKS[name]
    return _findings_of(name, entry, entry.fn(root, cfg))


class Tree(unittest.TestCase):
    """A temp directory dressed up as a small repo, plus dict-configs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def write(self, rel, text='x\n'):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def cfg(self, data=None):
        return make_config(self.root, data)

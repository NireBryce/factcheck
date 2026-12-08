"""Fixture tests. Pattern inherited from the ancestor tool's suite: build a
small tree in a temp directory, break one thing at a time, assert the
finding -- a clean run against a clean tree proves nothing about the check
that would catch it. Pure stdlib; no network, no git required except where
a check reads tracked files."""

from .helpers import isolate_git_config, strip_inherited_git_env

# Before any test module loads: a test must never reach the repo a git
# hook ran it from (see factcheck.testing.REPO_LOCAL_GIT_ENV), nor read the
# developer's own git config (see
# factcheck.testing.ISOLATED_GIT_CONFIG).
strip_inherited_git_env()
isolate_git_config()

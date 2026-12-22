"""Fixture tests. Each test builds a small tree in a temp directory, breaks
one thing and asserts the finding, because a clean run on a clean tree does
not show that a check can report anything. The tests use only the standard
library and no network, and need git only where a check reads tracked
files."""

from .helpers import isolate_git_config, strip_inherited_git_env

# Run this before any test module loads, so that no test acts on the repo a
# git hook ran it from (see factcheck.testing.REPO_LOCAL_GIT_ENV), nor read
# the developer's own git config (see
# factcheck.testing.ISOLATED_GIT_CONFIG).
strip_inherited_git_env()
isolate_git_config()

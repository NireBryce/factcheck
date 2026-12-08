"""Shared fixture plumbing for factcheck's own suite. The pieces live in
`factcheck.testing`, the public module consumers' plugin tests use too, so
the suite and those tests share one implementation."""
from factcheck.testing import (  # noqa: F401
    CONFIG_PAIR, ISOLATED_GIT_CONFIG, REPO_LOCAL_GIT_ENV, Tree,
    isolate_git_config, strip_inherited_git_env)

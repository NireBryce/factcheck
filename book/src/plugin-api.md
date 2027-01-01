# Plugin API

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

A plugin is a Python module that registers checks when it is imported.
List it in the config by its path relative to the repository root:

```toml
[plugins]
load = ["plugins/my-checks.py"]
paths = ["scripts/lib"]   # optional: directories plugins import from
```

A plugin's own directory is put first on `sys.path` before it loads,
so a plugin can be split across files. `paths` adds more repository
directories to `sys.path`, once each and before any plugin loads, for
code a plugin shares with the rest of the repository, such as a parser
that both a check and a script import. Entries resolve against the
root; an absolute one is used as given. A module beside a plugin
therefore shadows a same-named one in `paths`. A value that isn't a
list of strings, or an entry that isn't a directory, stops the run with
exit 2 and names it.

```python
# plugins/my-checks.py -- a complete minimal plugin
from factcheck.findings import Finding
from factcheck.registry import check

@check('my-roster', needs=(),          # needs=("gh",) if it runs gh
       reads={'my-roster': ('file',)})  # the config keys it reads
def check_my_roster(root, cfg):
    ...
    return [Finding('MY TAG', rel_path, "what's wrong")]
```

`reads` declares the config keys the check reads, as
`{section: (key, ...)}`. The `config-keys` check reports any section or
key in the config that no check declares, so a misspelled key is
reported instead of being ignored while the check uses its default. A key may be an `fnmatch` pattern,
such as `'*-counter'`, or `'*'` for a section whose keys are names the
user picks. A check that leaves `reads` out declares nothing, and
`config-keys` then accepts any key in the section named after the check.
`@fixer` takes the same `reads` argument.

A check must return an iterable of `Finding` objects, which is empty
when there is nothing to report. Read files with
`factcheck.textfile.read_text(path)`: it decodes UTF-8 whatever the
locale, and for a file that is not UTF-8 text it raises `NotText`, so the
run stops with exit status 2 and a message naming the file. `NotText` is
a `UnicodeDecodeError`, so a plugin that catches that to skip binary
files still works. A plugin that uses `Path.read_text()` gets the same
exit status, but the message cannot name the file.

To give a finding a line number, use
`factcheck.findings.at_line(path, text, offset)` for a regex match, or
number the lines of `factcheck.textfile.split_lines(text)`. Don't use
`text.splitlines()`: it also splits at characters such as a form feed, so
the numbers can differ from the ones an editor shows.

Returning a plain string, or `None` because of a forgotten `return`, stops
the run with exit status 2 and a message naming the check. If a helper
must run where factcheck is not importable, such as a git hook module,
have it return its own tuples or strings, and convert them to `Finding`
objects in the plugin.

Pass `review=True` to `Finding` when the check can be wrong; that makes
it a REVIEW finding, which does not fail a run by itself. Pass `see='...'` to attach
advice, which the run prints once after the findings.
[Writing a plugin](../../wiki/guides/writing-a-plugin.md) covers both.

Plugins and their tests may import `factcheck.findings`,
`factcheck.registry`, `factcheck.fixers`, `factcheck.mdcore`,
`factcheck.textfile` and `factcheck.testing`. These are the public API:
a signature change in them is announced in the PR. Other modules, such
as `factcheck.genregions` and `factcheck.checks.counts`, may change
without notice.

A registered check gets a subcommand with `--help`, a place in the
output order of `check`, and `--skip` support, with no step beyond
registering it. Loading a plugin module a second time replaces its checks rather than registering
them twice, so a caller can re-run the tool in the same process.
`plugins/example/pending-decisions.py` is the smallest real example.
Fixers register through `factcheck.fixers` and are never run by
`check`: fixers rewrite files, while checks only report. A fixer that a
plugin registers runs by name like a built-in one.

For a command name it does not know, the command line loads plugins
before it looks the name up. It loads them from `--root` if that is given,
else from the argument after the name if that is a directory, else from
the current directory. So `factcheck my-roster path/to/repo` runs a
plugin's check on that repository, as it does for a built-in check. A
fixer's arguments are files, so a directory given to a fixer is never its
root.

A plugin can also register a generated region with
`factcheck.genregions`, which the `generated` check and the
`fix-generated` fixer then keep current; the book's
[Generating a table](generating-a-table.md) chapter builds one.
`genregions` is not yet among the public API modules, so its signatures
may change.

Test a plugin with `factcheck.testing`, the helpers factcheck's own suite
uses: `Tree` (a unittest case with a temporary directory, not a git
repository, and a `write` helper),
`make_config(root, data)`, and `run_check(name, root, config)`, which
loads the plugins the config lists, runs one check and validates its
result as a real run does. The helpers use only the standard library,
so the test runs under a bare `python3` with factcheck on
`PYTHONPATH`:

```python
import pathlib
from factcheck.testing import Tree, run_check

# tests/ sits beside plugins/ in the consuming repo.
PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins/my-checks.py'

class RosterTest(Tree):
    def test_missing_host_is_found(self):
        self.write('docs/hosts.md', '# Hosts\n')
        found = run_check('my-roster', self.root,
                          {'plugins': {'load': [str(PLUGIN)]}})
        self.assertEqual([item.tag for item in found], ['MY TAG'])
```

The temp tree holds only what the test writes, so the example loads the
plugin by absolute path from its real place in the consuming repo; a
relative path resolves against the temp tree. `run_check` returns each
finding's path as the check built it, relative or absolute; only the
command line rewrites absolute paths relative to the root. `run_check`
lets a check's exceptions reach the test, including the not-a-git-checkout
error a real run reports as skipped. A test that runs git should
call `strip_inherited_git_env()` and `isolate_git_config()` once before
it starts, as factcheck's own suite does: the first stops it reaching the
repo a git hook ran it from, the second stops it reading the developer's
global git config.

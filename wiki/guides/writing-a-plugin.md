# Writing a plugin

_Last modified: 2026-12-22_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page takes a repository-specific check from the first line of its
plugin to a fixture test and a run on the real docs. A plugin is a
Python file in your repository that registers checks when factcheck
loads it. The API it uses is documented in the book's
[Plugin API](../../book/src/plugin-api.md) chapter; this page is the procedure around it.
The book's [walk-through](../../book/src/walkthrough.md) writes the
plugin this page tests.

## Contents

- [Quick facts](#quick-facts)
- [Find the claim in real docs first](#find-the-claim-in-real-docs-first)
- [Decide hard or REVIEW](#decide-hard-or-review)
- [Write the check](#write-the-check)
- [Test it against the case it exists to catch](#test-it-against-the-case-it-exists-to-catch)
- [Run it on the real repository](#run-it-on-the-real-repository)
- [When the check belongs in factcheck](#when-the-check-belongs-in-factcheck)

## Quick facts

- Search the docs for the sentence shape first; a check on a shape that
  never occurs reports nothing.
- Hard finding only when the check is sure; otherwise `review=True`.
- Register with `@check('name')`; return a list of `Finding` objects.
- Read files with `cfg.scope(...)` and `factcheck.textfile.read_text`;
  read settings with `cfg.section('name')` and declare them with
  `reads=`, so `config-keys` catches a misspelled key.
- Test with `factcheck.testing` (`Tree`, `run_check`): one case it must
  catch, one it must pass, inputs copied from real docs.
- Break the check on purpose and watch the test fail.
- List the file under `[plugins] load`; run `factcheck <name>` on the
  real docs and read every finding.

## Find the claim in real docs first

Before writing any code, search your docs for the sentence shape the
check will read, and copy a few real examples into a scratch file. A
check built on a shape that never occurs in your docs reports nothing,
and a run that reports nothing looks the same as a run over correct
docs. For a check on a host roster, for example:

```sh
grep -rni --include='*.md' -E 'all [a-z0-9]+ hosts' docs/
```

If the search finds nothing, the check has nothing to read. Change the
shape it looks for, or don't write it.

## Decide hard or REVIEW

A hard finding fails the run. Report one only when the check is sure
the claim is wrong, as when a link names a file that does not exist.
Report a REVIEW finding (`review=True`) when the check can be wrong: a
heuristic over prose, a name that might be historical, a count that
might mean something else. A REVIEW finding does not fail a run by
itself, so a wrong guess costs a reader a look and blocks no commit.

When the check can report a line that is correct, let the line opt out
with a marker such as `<!-- todo-ok: reason -->`. factcheck does not
handle markers for you: the check must skip any line that matches one,
as the core checks do (`path-ok`, `count-ok`, `symbol-ok`; see
`PATH_OK` in `factcheck/checks/paths.py`). The core checks do not reject
an empty reason, so writing one is a convention; the reason tells the
next reader why the line is exempt.

## Write the check

Register a function with `@check('name')`. It receives the repository
root and the config, and returns a list of `Finding` objects. The
book's walk-through builds a complete example, a `todo` check that
reports a line containing `TODO`, in
[Write a plugin](../../book/src/walkthrough.md#write-a-plugin). The
test below is written for that plugin.

A finding is `Finding(tag, path, message)`. `tag` is the short
upper-case label printed first (`TODO`); `path` is the file, followed by
`:line` when the finding has one (`f'{path}:{number}'`); `message` says
what is wrong. `root` is an absolute `pathlib.Path`, and `cfg.scope()`
returns a sorted list of absolute `Path`s.

The parts of the plugin API most checks use are:

- Read files with `factcheck.textfile.read_text`. For a file that is not
  UTF-8 it stops the run with a message that names the file.
- Read the files of a scope with `cfg.scope('docs')`, so the check
  follows the repository's scope settings and never reads a symlink.
- Read the check's own settings with `cfg.section('todo')`, which is
  the `[todo]` table of the config, or an empty one.
- Declare the settings the check reads with
  `@check('todo', reads={'todo': ('pattern',)})`. The `config-keys`
  check then reports a key in `[todo]` that the check does not read,
  such as a misspelled one. Without `reads`, `config-keys` accepts any
  key in `[todo]`.
- Skip code with `factcheck.mdcore`. `mdcore.fences.iter_lines(text)`
  yields `(lineno, line, in_fence)`, and `mdcore.links.prose(text)`
  returns the text with fenced blocks and inline code blanked to
  spaces, keeping line numbers. Without them, a check reports words
  inside code examples.
- Give a finding advice with `see='...'`. After all the findings,
  factcheck prints each distinct piece of advice once, with the tags it
  applies to: `  -> TODO: see docs/style.md#todos`.
- `@check('name', needs=('gh',))` makes factcheck skip the check, and
  say so, on a machine without that capability.
  `factcheck/capabilities.py` lists the capabilities it knows. A name
  that file does not list counts as unavailable, so a misspelled
  capability skips the check on every machine.

`factcheck.fixers`, `register_counter` in `factcheck.checks.counts`,
`register_tree` in `factcheck.checks.commands` and `factcheck.genregions`
are further extension points. `checks.*` and `genregions` are not public
API modules, so their signatures may change. A `@fixer` registered by a
plugin runs by name like a built-in fixer. The book's
[Plugin API](../../book/src/plugin-api.md) says which directory the
command line loads the plugins from.

A path in a finding may be absolute. The command line prints it relative
to the repository root.

## Test it against the case it exists to catch

A run that reports nothing does not show that a check works. Write a
test that gives the check the case it was written for and asserts a
finding, and a second test that gives it correct input and asserts
none. Copy the test inputs from the real docs you collected in the first
step: an input you invent tests only what you expect the docs to look
like.

`factcheck.testing` holds the helpers factcheck's own tests use. `Tree`
is a `unittest.TestCase` with a temporary directory and a `write`
helper; `run_check` loads the plugins a config lists and runs one check.
Save this as `tests/test_todo.py`, beside the `plugins/` directory; <!-- path-ok: a file of the reader's repository -->
`unittest discover` runs only files whose names start with `test`:

```python
import pathlib
import unittest

from factcheck.testing import Tree, run_check

PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins' / 'todo.py'
CONFIG = {'plugins': {'load': [str(PLUGIN)]}}


class TodoTest(Tree):
    def test_todo_line_is_found(self):
        self.write('docs/page.md', '# Page\n\nTODO: finish this.\n')
        found = run_check('todo', self.root, CONFIG)
        self.assertEqual([item.tag for item in found], ['TODO'])
        self.assertTrue(found[0].path.endswith('docs/page.md:3'))

    def test_finished_page_passes(self):
        self.write('docs/page.md', '# Page\n\nDone.\n')
        self.assertEqual(run_check('todo', self.root, CONFIG), [])


if __name__ == '__main__':
    unittest.main()
```

The plugin path is absolute because the temporary repository holds only
what the test writes. `run_check` returns paths as the check made them,
which here are absolute, so the test compares the end of the path.

factcheck must be importable when the test runs. If you installed it
with pip into the Python that runs the tests, it already is. With a
clone of factcheck, put the clone on `PYTHONPATH`:

```sh
PYTHONPATH=/path/to/factcheck python3 -m unittest discover -s tests
```

Then break the check on purpose, for example by searching for the wrong
word, and confirm the first test fails. A test that passes against a
broken check tests nothing.

A `Tree` directory is not a git repository. A check that reads
git-tracked files needs one: run `git init` in `self.root` in `setUp`.
A test that runs git should call `strip_inherited_git_env()` and
`isolate_git_config()` from `factcheck.testing` once, at module level,
before it starts.
The first stops a test run from a git hook acting on the hook's
repository; the second stops it reading your global git config.

## Run it on the real repository

List the plugin in the config file, `.agents/factcheck`, then run the
check by name:

```toml
[plugins]
load = ["plugins/todo.py"]
```

```sh
factcheck todo
```

Read every finding. On the first run, a check that reports nothing on
real docs is as suspect as one that reports hundreds of findings: add
`TODO` to one real line and confirm the check reports it. When the check reports
a line that is right, fix the check before reaching for its opt-out
marker. A marker hides that one line; a fix to the check covers every
line like it.

## When the check belongs in factcheck

A plugin whose check other repositories could use may belong in
factcheck. [Moving a plugin into factcheck](moving-a-plugin-into-factcheck.md)
says how to tell, and how to move it without losing a finding.

See also: [rolling out factcheck](rolling-out-factcheck.md) ·
[guides index](00-INDEX.md)

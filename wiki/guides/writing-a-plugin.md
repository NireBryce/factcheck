# Writing a plugin

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This page takes a repository-specific check from the first line of its
plugin to a fixture test and a run on the real docs. A plugin is a
Python file in your repository that registers checks when factcheck
loads it. The API it uses is documented under "Plugins" in the
[README](../../README.md#plugins); this page is the procedure around it.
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
  read settings with `cfg.section('name')`.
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
grep -rn --include='*.md' -E 'all [a-z0-9]+ hosts' docs/
```

If the search finds nothing, the check has nothing to read. Change the
shape it looks for, or don't write it.

## Decide hard or REVIEW

A hard finding fails the run. Report one only when the check is sure
the claim is wrong, as when a link names a file that does not exist.
Report a REVIEW finding (`review=True`) when the check can be wrong: a
heuristic over prose, a name that might be historical, a count that
might mean something else. A REVIEW finding never fails a run, so a
wrong guess costs a reader a look and blocks no commit.

When a check could be wrong on a line that is right, give it an opt-out
marker: a comment such as `<!-- todo-ok: reason -->` on the line, with
a required reason. The core checks use this form (`path-ok`,
`count-ok`, `symbol-ok`), and the reason tells the next reader why the
line is exempt.

## Write the check

Register a function with `@check('name')`. It receives the repository
root and the config, and returns a list of `Finding` objects:

```python
from factcheck.findings import Finding
from factcheck.registry import check
from factcheck.textfile import read_text


@check('todo')
def check_todo(root, cfg):
    findings = []
    for path in cfg.scope('docs'):
        for number, line in enumerate(read_text(path).splitlines(), 1):
            if 'TODO' in line:
                findings.append(Finding('TODO', f'{path}:{number}',
                                        'an unfinished sentence was committed'))
    return findings
```

- Read files with `factcheck.textfile.read_text`. For a file that is not
  UTF-8 it stops the run with a message that names the file.
- Read the files of a scope with `cfg.scope('docs')`, so the check
  follows the repository's scope settings and never reads a symlink.
- Read the check's own settings with `cfg.section('todo')`, which is
  the `[todo]` table of the config, or an empty one.
- Give a finding advice with `see='...'`. factcheck prints it once after
  all the findings, for each kind of finding.
- `@check('name', needs=('gh',))` makes factcheck skip the check, and
  say so, on a machine without that capability.
  `factcheck/capabilities.py` lists the capabilities it knows.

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
is a `unittest.TestCase` with a temporary repository and a `write`
helper; `run_check` loads the plugins a config lists and runs one check:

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

factcheck must be importable when the test runs. In a clone of
factcheck, put the clone on `PYTHONPATH`:

```sh
PYTHONPATH=/path/to/factcheck python3 -m unittest discover -s tests
```

Then break the check on purpose, for example by searching for the wrong
word, and confirm the first test fails. A test that passes against a
broken check tests nothing.

A test that runs git should call `strip_inherited_git_env()` and
`isolate_git_config()` from `factcheck.testing` once before it starts.
The first stops a test run from a git hook acting on the hook's
repository; the second stops it reading your global git config.

## Run it on the real repository

List the plugin under `[plugins] load` in the config, then run the check
by name:

```sh
factcheck todo
```

Read every finding. On the first run, a check that reports nothing on
real docs is as suspect as one that reports hundreds of findings: break
one real line and confirm the check reports it. When the check reports
a line that is right, fix the check before reaching for its opt-out
marker. A marker hides that one line; a fix to the check covers every
line like it.

## When the check belongs in factcheck

A check that tests a fact every repository shares, such as a kind of
link or a kind of reference, may belong in factcheck itself. A check
that enforces one way of keeping docs belongs there as a bundled plugin,
off until a config turns it on. Propose either as an issue in
factcheck's repository, with the plugin and its tests attached. The
steps for adding one are in [adding a check](../internals/adding-a-check.md).

See also: [rolling out factcheck](rolling-out-factcheck.md) ·
[guides index](00-INDEX.md)

# Generating a table

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->


Some docs restate facts the repository already holds: a table of the
scripts under `scripts/`, of the services a config runs, of the checks
a tool registers. Written by hand, such a table is wrong from the first
script someone adds without updating it. A *generated region* is a
table that a plugin renders from those facts. factcheck's `generated`
check fails while the table differs from what the plugin renders, and
the `fix-generated` fixer rewrites it.

A table usually also has a column nobody can derive from the files,
such as a description of what each script does. The region marks that
column as *hand-written*: the fixer keeps each row's hand-written cells
when it regenerates the table, and the check fails while one is empty.

This chapter builds a repository with two scripts and a README that
lists them. Like the walk-through, it is run by the test suite, so the
output shown is what factcheck prints.

## Write the plugin

Create the repository and its scripts:

<!-- walkthrough: run -->
```console
$ git init -q tools
$ cd tools
$ mkdir -p scripts plugins .agents
$ touch scripts/build.sh scripts/test.sh
```

A generated region is defined by a plugin, because only the repository
knows where its facts are. This one reads `scripts/` and yields one row
for each script:

<!-- walkthrough: file plugins/scripts_table.py -->
```python
from factcheck import genregions
from factcheck.genregions import GenError, Region


def script_rows(root):
    scripts = sorted((root / 'scripts').glob('*.sh'))
    if not scripts:
        raise GenError('no scripts under scripts/')
    for script in scripts:
        key = f'`scripts/{script.name}`'
        yield key, {'Script': key}


genregions.register(Region(
    'scripts-table', 'README.md', 'the files under scripts/',
    ['Script', 'What it does'], 'Script', ['What it does'], script_rows))
```

`Region` takes, in order:

- the region's name, which the page's marker comment uses;
- the page the region is on;
- a note saying where the facts come from, which the fixer writes into
  the marker and the findings quote;
- the table's column headers;
- the key column, whose cell identifies a row;
- the hand-written columns;
- the function that yields the rows.

The function yields each row as a pair: the row's id and a dictionary
of its generated cells. The fixer matches a row of the new table to a
row of the old one by the id, to carry its hand-written cells over, so
use the key cell's text as the id. The function raises `GenError` when
the facts are missing: the check reports it, where an empty table would
pass.

List the plugin in the config:

<!-- walkthrough: file .agents/factcheck -->
```toml
[plugins]
load = ["plugins/scripts_table.py"]
```

## Generate the table

Mark where the table goes with an empty region:

<!-- walkthrough: file README.md -->
```md
# tools

## Scripts

<!-- generated:scripts-table -->
<!-- /generated -->
```

The check reports the region as stale, and each script's description
as missing:

<!-- walkthrough: run -->
```console
$ factcheck check
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/build.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/test.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
STALE GENERATED  README.md: region 'scripts-table' does not match the files under scripts/ -- regenerate (edit the source, not the region)
```

`fix-generated` writes the table. It still reports the empty cells,
because only a person can fill them in:

<!-- walkthrough: run -->
```console
$ factcheck fix-generated README.md
updated  README.md
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/build.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/test.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
```

Fill in the descriptions. The README now reads:

<!-- walkthrough: file README.md -->
```md
# tools

## Scripts

<!-- generated:scripts-table -- from the files under scripts/, by factcheck; change the source, not this table. Hand-written, kept per row: What it does -->

| Script | What it does |
|---|---|
| `scripts/build.sh` | Builds the release archive. |
| `scripts/test.sh` | Runs the tests. |

<!-- /generated -->
```

The fixer rewrote the start marker to say where the table comes from
and which column is hand-written, for the next person who edits the
page.

<!-- walkthrough: run -->
```console
$ factcheck check
check: no findings
```

## Add and remove a script

Add a script, and the table is stale again:

<!-- walkthrough: run -->
```console
$ touch scripts/lint.sh
$ factcheck check
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/lint.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
STALE GENERATED  README.md: region 'scripts-table' does not match the files under scripts/ -- regenerate (edit the source, not the region)
```

Regenerating adds the new row and keeps the other rows' descriptions:

<!-- walkthrough: run -->
```console
$ factcheck fix-generated README.md
updated  README.md
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/lint.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
$ grep '^|' README.md
| Script | What it does |
|---|---|
| `scripts/build.sh` | Builds the release archive. |
| `scripts/lint.sh` |  |
| `scripts/test.sh` | Runs the tests. |
```

When a script is removed, the fixer drops its row and prints the
description the row carried, so the text is not lost without notice:

<!-- walkthrough: run -->
```console
$ rm scripts/build.sh
$ factcheck fix-generated README.md
dropped  README.md: region 'scripts-table' row '`scripts/build.sh`' (no longer in the files under scripts/); its hand cells were {'What it does': 'Builds the release archive.'}
updated  README.md
EMPTY HAND CELL  README.md: region 'scripts-table' row '`scripts/lint.sh`' has no What it does -- it is hand-written; fill it in (the generated columns come from the files under scripts/)
```

## When the facts are missing

With no scripts left, the plugin raises `GenError`, and the check
reports it instead of passing an empty table:

<!-- walkthrough: run -->
```console
$ rm scripts/*.sh
$ factcheck check
GEN ERROR  README.md: region 'scripts-table': no scripts under scripts/
$ echo $?
1
```

## Where to go next

- The wiki's guide to
  [keeping copies in step](../../wiki/guides/keeping-copies-in-step.md)
  compares a generated region with a marked block, a mirror and a pin,
  and lists the mistakes the checks report.
- The README's [checks table](../../README.md#the-checks) is itself a
  generated region, rendered by `plugins/readme_checks_table.py`.

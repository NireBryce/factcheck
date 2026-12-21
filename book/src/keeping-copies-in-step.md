# Keeping copies in step

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

Some text has to appear in more than one file: a bug-reporting policy in
the README and in the contributing guide, install steps in two guides, a
table of every command in the README. A copy edited by hand drifts from
its original the first time someone changes one and forgets the other.
factcheck keeps such copies identical, and its fixers rewrite them from
their source.

This chapter builds a small repository and uses three of the ways
factcheck does this: a block library, a mirror and a pin. The fourth, a
generated region, is a table rendered by a plugin; the wiki's guide to
[keeping copies in step](../../wiki/guides/keeping-copies-in-step.md)
shows how to write one and how to choose between all four. Like the
walk-through, this chapter is run by the test suite, so the output shown
is what factcheck prints.

## A marked block

A marked block is a region of a file between two HTML comments that
name it, `<!-- block:NAME -->` and `<!-- /block:NAME -->`. The comments
render as nothing, so a reader sees only the text between them. Every
other mechanism in this chapter is built on marked blocks.

Create a repository with a README and a contributing guide. Both explain
how to report a bug, in a block named `bug-reports`:

<!-- walkthrough: run -->
```console
$ git init -q copies
$ cd copies
$ mkdir -p .agents/blocks docs
```

<!-- walkthrough: file README.md -->
```md
# demo

## Install

<!-- block:install -->
Run `make install`.
<!-- /block:install -->

## Bugs

<!-- block:bug-reports -->
Report a bug by opening an issue. Paste the command you ran and
everything it printed.
<!-- /block:bug-reports -->
```

<!-- walkthrough: file docs/contributing.md -->
```md
# Contributing

## Setting up

<!-- block:install -->
Run `make install`.
<!-- /block:install -->

## Bugs

<!-- block:bug-reports -->
Report a bug by email.
<!-- /block:bug-reports -->
```

The two copies already disagree. Nothing reports it yet, because
factcheck does not know which text is the original.

## A block library

A block library is a directory with one file per shared passage. The
file `bug-reports.md` in it is the original text of every block named <!-- path-ok: a file of the chapter's demo repository -->
`bug-reports`. Write the library file, and name the directory in the
config:

<!-- walkthrough: file .agents/blocks/bug-reports.md -->
```md
Report a bug by opening an issue. Paste the command you ran and
everything it printed.
```

<!-- walkthrough: file .agents/factcheck -->
```toml
[blocks]
dir = ".agents/blocks"
```

<!-- walkthrough: run -->
```console
$ git add -A
$ git commit -qm "docs: README and contributing guide"
$ factcheck check
BLOCK DRIFT  docs/contributing.md: block 'bug-reports' (lines 12-12) differs from the library file, first at block line 1 column 17 (library '...eport a bug by opening an issue. Paste the command...', here '...eport a bug by email.'); edit the library file, then run `factcheck fix-blocks docs/contributing.md`
$ echo $?
1
```

The `blocks` check compares every block named after a library file with
that file, and reports the first difference. The README's copy matches,
so only the contributing guide is reported. `fix-blocks` rewrites the
blocks in the files you name from the library:

<!-- walkthrough: run -->
```console
$ factcheck fix-blocks docs/contributing.md
updated  docs/contributing.md (bug-reports)
$ factcheck check
check: no findings
```

To change the policy later, edit the library file and run `fix-blocks`
on every file that carries the block. A library suits a passage that
appears in many files, because each copy is compared with one file.

## A mirror

A mirror makes one region of a file the original and another region the
copy, with no library file. It suits a passage that lives naturally in
one document, such as install steps that belong in the README. Both
files above mark the install steps as a block named `install`. Add a
mirror to the config that names the README's block as the source:

<!-- walkthrough: file .agents/factcheck -->
```toml
[blocks]
dir = ".agents/blocks"

[[mirrors]]
id = "install"
source = { file = "README.md", block = "install" }
target = { file = "docs/contributing.md", block = "install" }
```

Change the install command in the README only:

<!-- walkthrough: file README.md -->
```md
# demo

## Install

<!-- block:install -->
Run `make install PREFIX=~/.local`.
<!-- /block:install -->

## Bugs

<!-- block:bug-reports -->
Report a bug by opening an issue. Paste the command you ran and
everything it printed.
<!-- /block:bug-reports -->
```

<!-- walkthrough: run -->
```console
$ factcheck check
MIRROR DRIFT  docs/contributing.md: mirror 'install': lines 6-6 differ from README.md:6-6, first at region line 1 column 18 (source '...n `make install PREFIX=~/.local`.', target '...n `make install`.'); edit the source, then run `factcheck fix-mirrors install`
$ factcheck fix-mirrors install
updated  docs/contributing.md (mirror 'install')
$ factcheck check
check: no findings
```

`fix-mirrors all` copies every mirror at once. A mirror's source and
target can also be a heading's section or a range of lines, but a block
on both sides is the safest selector: a heading selector includes the
heading line, so the two headings would have to match too.

## A pin

A pin names a region of a file by its structure, such as "the section
under the heading Bugs", so that a test or a script can refer to the
region without using line numbers that change on every edit. The `pins`
check fails when a pin no longer resolves to exactly one region.

`factcheck pin-gen README.md --id bugs --heading Bugs` prints a pin for
the README's Bugs section, and `--write` adds it to the config. Add it by
hand here:

<!-- walkthrough: file .agents/factcheck -->
```toml
[blocks]
dir = ".agents/blocks"

[[mirrors]]
id = "install"
source = { file = "README.md", block = "install" }
target = { file = "docs/contributing.md", block = "install" }

[[pins]]
id = "bugs"
file = "README.md"
heading = "Bugs"
contains = "<!-- block:bug-reports -->"
```

`contains` is text the region must still hold. `pin-show` prints where
each pin resolves today:

<!-- walkthrough: run -->
```console
$ factcheck pin-show
bugs README.md:9-14  ## Bugs
```

Rename the heading in the README, as an edit for another reason would:

<!-- walkthrough: run -->
```console
$ sed 's/^## Bugs$/## Reporting bugs/' README.md > README.new
$ mv README.new README.md
$ factcheck check
UNRESOLVED PIN  README.md: no heading 'Bugs'
$ echo $?
1
```

The pin fails instead of pointing at the wrong text. Update the pin's
`heading` to the new name, or put the heading back.

## Which to use

- Use a **block library** for a passage repeated in many files.
- Use a **mirror** for a passage with one natural home and one copy.
- Use a **pin** when something outside the docs needs to find a region.
- Use a **generated region** for text derived from the repository, such
  as a table of every check; it needs a plugin.

The README's sections
[Pins](../../README.md#pins) and
[Marked blocks and mirrors](../../README.md#marked-blocks-and-mirrors)
list every selector and setting.

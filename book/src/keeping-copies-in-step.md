# Keeping copies in step

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

Some text has to appear in more than one file: a bug-reporting policy in
the README and in the contributing guide, install steps in two guides, a
table of every command in the README. A copy stops matching its
original the first time someone changes one and forgets the other, and git
does not report the difference. factcheck does: it reports a copy that
differs from its source, and its fixers rewrite the copy from the source
when you run them.

This chapter builds a small repository and keeps copies identical in
two ways, with a block library and with a mirror. It also adds a pin,
which lets a script find a region without line numbers. A third way of
keeping copies identical, a generated region, is a table rendered by a
plugin; the next chapter,
[Generating a table](generating-a-table.md), builds one. Like the
[walk-through](walkthrough.md), this chapter is run by the test suite,
so the output shown is what factcheck prints.

## A text portal

A text portal is a region of a file between two HTML comments that
name it, `<!-- block:NAME -->` and `<!-- /block:NAME -->`. The comments
render as nothing, so a reader sees only the text between them. The
original of that text is the portal source. factcheck's messages and
config call a portal a block, after the word in its comments. A block
library works only on text portals. A mirror or a pin can also name a
text portal, which is the most reliable way for them to find a
region.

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

The two copies already differ. Nothing reports it yet, because no
config says which text is the original.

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

`fix-blocks` replaces only the lines between the two markers. The
markers stay as they are, including any note written on the opening
one, so there is no need to delete the old text first.

To add the passage to another file, write the two markers with nothing
between them, and `fix-blocks` fills in the text:

<!-- walkthrough: file docs/faq.md -->
```md
# FAQ

## Where do I report a bug?

<!-- block:bug-reports -->
<!-- /block:bug-reports -->
```

<!-- walkthrough: run -->
```console
$ factcheck fix-blocks docs/faq.md
updated  docs/faq.md (bug-reports)
$ cat docs/faq.md
# FAQ

## Where do I report a bug?

<!-- block:bug-reports -->

Report a bug by opening an issue. Paste the command you ran and
everything it printed.

<!-- /block:bug-reports -->
$ git add docs/faq.md
$ factcheck check
check: no findings
```

The `blocks` check only reads files, and factcheck never runs
`fix-blocks` by itself. A hook or a CI job that runs `factcheck check`
fails on a stale copy, and you run the fixer. To change the policy
later, edit the library file, run `factcheck check` to list each file
whose copy is now stale, and run `fix-blocks` on those files. A library
suits a passage that appears in many files, because each copy is
compared with one file.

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

`fix-mirrors all` copies every mirror's source over its target. A
mirror's source and target can also be a heading's section, a single
`line`, or the lines from one matching text to another (`start` and
`end`). A block on both sides is the safest selector, because a heading
or `start`/`end` selector includes its boundary lines, so those
lines would have to match on both sides too.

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

`contains` is text the region must still hold; if an edit removes it,
the `pins` check fails. `pin-show` prints where each pin resolves
today:

<!-- walkthrough: run -->
```console
$ factcheck pin-show
bugs README.md:9-14  ## Bugs
```

Rename the heading in the README, as an unrelated edit might:

<!-- walkthrough: run -->
```console
$ sed 's/^## Bugs$/## Reporting bugs/' README.md > README.new
$ mv README.new README.md
$ factcheck check
UNRESOLVED PIN  README.md: no heading 'Bugs'
$ echo $?
1
```

The `pins` check fails instead of letting the pin point at the wrong
text. Update the pin's `heading` to the new name, or put the
heading back.

## Which to use

- Use a **block library** for a passage repeated in many files.
- Use a **mirror** for a passage with one natural home and one copy.
- Use a **pin** when something outside the docs needs to find a region.
- Use a **generated region** for text derived from the repository, such
  as a table of every check; it needs a plugin
  ([Generating a table](generating-a-table.md)).

[Blocks, mirrors and pins](blocks-mirrors-pins.md) lists every selector
and setting.

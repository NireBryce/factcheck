# Blocks, mirrors and pins

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This chapter is the reference for the three features the
[Keeping copies in step](keeping-copies-in-step.md) chapter teaches.

## Marked blocks and mirrors

The wiki's [guide](../../wiki/guides/keeping-copies-in-step.md) says when
to use which.

Marked blocks and mirrors keep a passage that appears in more than one
file identical: factcheck reports a copy that differs, and a fixer
rewrites it. A marked block is a region of a file between two marker
comments. The markers render as nothing in markdown and do nothing in
code:

```md
<!-- block:write-plainly -- copied from AGENTS.md; edit it there -->

The block's text.

<!-- /block:write-plainly -->
```

A marker line starts with a comment leader (`<!--`, `#`, `//`, `/*`, `;`
or `--`), so the same syntax works in markdown, Python, shell, TOML, Nix,
C and SQL: `# block:name` and `# /block:name` in a shell script. In a
markdown file only the `<!--` form counts, because `# block:name` there is
a heading. Text after the name is a note for readers. A name appears once
per file. In a markdown file, a marker inside a fenced code block is not read as
a marker, so the example above is not a real block. A pin's
`block = "name"` selector resolves to the lines between the markers.

A mirror declares that one region of a file is a copy of another, and
the `mirrors` check reports the copy when it differs from the original. Each
`[[mirrors]]` entry names a `source` and a `target`, each a file plus one
pin selector:

```toml
[[mirrors]]
id = "write-plainly"
source = { file = "AGENTS.md", block = "write-plainly" }
target = { file = "wiki/style-guide.md", block = "write-plainly" }
```

The `mirrors` check compares the two regions, ignoring blank lines at
their edges and trailing whitespace, and reports `MIRROR DRIFT` with the
first differing line when they differ. Edit the source, then copy it
over the target:

```sh
factcheck fix-mirrors write-plainly   # or `all`
```

Use `block` selectors on both sides where you can. A heading or a
`start`/`end` pair includes its own boundary lines, so the source's
heading would have to match the target's too.

A block library is a directory that holds one shared passage per file,
and the `blocks` check compares every marked copy with its file. Name
the directory, and mark the passage wherever it should
appear:

```toml
[blocks]
dir = "docs/blocks"          # docs/blocks/write-plainly.md is block write-plainly
```

The `blocks` check reads the files in the `blocks` scope (default
`**/*.md`; set `[scopes] blocks` to include code files) and reports
`BLOCK DRIFT` for each block whose name is a library file and whose text
differs from it. Blocks with other names are left to mirrors. A library
file that no document marks is a REVIEW finding (`library block 'name'
is not marked in any file of the blocks scope`). Edit the library
file, then rewrite the copies:

```sh
factcheck fix-blocks AGENTS.md wiki/style-guide.md
```

`fix-blocks` replaces only the lines between the markers and keeps the
markers, including any note on the opening one, so there is no need to
delete the old text first. To add a library block to a new page, write
the two markers with nothing between them and run `fix-blocks` on the
page; it fills in the text. A file whose copies already match is left
unchanged. The `blocks` check never writes, and nothing runs
`fix-blocks` for you: a stale copy fails `factcheck check` until you
run the fixer.

A block can be inside another one, but two blocks cannot overlap. When a
library file contains the markers of another library block, its text
between them has to match that block's own library file. If the two
differ, or if new text would leave a marker without its partner,
`fix-blocks` says so, leaves the file as it was and exits 1.

The library text is copied as written, so a block inside a code file
needs a library file whose lines already carry that language's comment
leader.

Every file directly in the library whose name does not start with `.`
must be UTF-8 text; any other file there,
such as an image, is a `BAD BLOCKS` finding. A document in the scope
that is not UTF-8 is still checked, but `fix-blocks` will not rewrite it.


## Pins

Tests and tools outside the docs sometimes need to refer to a specific
region of a document. A line number stops pointing at the region after
any edit above it. A pin identifies the region by its structure instead, with one
`[[pins]]` entry per region in the config file:

```toml
[[pins]]
id = "install-steps"
file = "README.md"
start = "## Install"
end = "## Uninstall"
contains = "pipx install"   # optional: this text must be inside the region
```

A pin takes exactly one selector: `line = N` (one line), `start` with
an optional `end`, `heading` with an optional `level`, or `block`.
`start` and `end` match any line that contains the text; each must match
exactly one line (`end` is searched after `start`), and the region
includes both lines. `heading` (with an optional `level`) selects a
section the same way a markdown renderer nests headings; a heading
inside a fenced code block is never matched. `block` selects the lines
between two marker comments, described under [Marked blocks and
mirrors](#marked-blocks-and-mirrors). The `pins` check reports a hard
finding when a pin no longer resolves, when it matches more than one
place (AMBIGUOUS PIN; it never uses the first match), or when its
`contains` text is gone, so a pin whose region was moved or rewritten
fails the run instead of pointing at the wrong text. You can generate
pins from the current file (`--write` adds them to the config) and show
where existing pins resolve:

```sh
factcheck pin-gen README.md --id install-steps --heading Install
factcheck pin-show              # one line per pin: "id file:lo-hi" and the region's first non-blank line
```

`pin-show` exits 1 when any pin does not resolve, so a script can
detect a pin that no longer points anywhere. Without `--contains`,
`pin-gen` sets the pin's `contains` to the region's first non-blank
line, or, for a `heading` pin, the first non-blank line under the
heading.

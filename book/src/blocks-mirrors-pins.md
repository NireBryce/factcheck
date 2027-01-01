# Text portals, mirrors and pins

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This chapter is the reference for the three features the
[Keeping copies in step](keeping-copies-in-step.md) chapter teaches.

## Text portals and mirrors

The wiki's [guide](../../wiki/guides/keeping-copies-in-step.md) says when
to use which.

Text portals and mirrors keep a passage that appears in more than one
file identical: factcheck reports a copy that differs, and a fixer
rewrites it. The copy is a text portal: the lines between two comments
called markers. The original is its portal source, which is a file in a
portal library or the source region of a mirror.
The markers render as nothing in markdown and do nothing in code. Their
keyword is `block`:

```md
<!-- block:write-plainly -- from AGENTS.md; edit it there -->

The portal's text.

<!-- /block:write-plainly -->
```

A marker line starts with a comment leader (`<!--`, `#`, `//`, `/*`, `;`
or `--`), so the same syntax works in markdown, Python, shell, TOML, Nix,
C and SQL: `# block:name` and `# /block:name` in a shell script. In a
markdown file only the `<!--` form counts, because `# block:name` there is
a heading. In a markdown file, a marker inside a fenced code block is not
read as a marker, so the example above is not a real portal. A pin's
`portal = "name"` selector resolves to the lines between the markers.

A name is made of ASCII letters, digits, `_`, `-` and `.`, and appears
once per file. Each part between dots starts and ends with a letter, a
digit or `_`. Any other name is an error.

The text after the name can say which file to edit, as `-- from PATH` or
as `source="PATH"`. Any other text there is a note for readers. A
`source=` without a quoted path, or two different paths, is an error.
factcheck does not check that the path exists.

The [text portal specification](https://github.com/NireBryce/text-portal/blob/main/SPEC.md)
defines the format in full, for programs other than factcheck that read
or fill portals. It is a repository of its own, with test cases that such
a program can run.

A mirror declares that one region of a file is a copy of another, and
the `mirrors` check reports the copy when it differs from the original. Each
`[[mirrors]]` entry names a `source` and a `target`, each a file plus one
pin selector:

```toml
[[mirrors]]
id = "write-plainly"
source = { file = "AGENTS.md", portal = "write-plainly" }
target = { file = "wiki/style-guide.md", portal = "write-plainly" }
```

The `mirrors` check compares the two regions, ignoring blank lines at
their edges and trailing whitespace, and reports `MIRROR DRIFT` with the
first differing line when they differ. Edit the source, then copy it
over the target:

```sh
factcheck fix-mirrors write-plainly   # or `all`
```

Use `portal` selectors on both sides where you can. A heading or a
`start`/`end` pair includes its own boundary lines, so the source's
heading would have to match the target's too.

A portal library is a directory that holds one shared passage per file,
and the `portals` check compares every marked copy with its file. Name
the directory, and mark the passage wherever it should
appear:

```toml
[portals]
dir = "docs/blocks"          # docs/blocks/write-plainly.md is portal write-plainly
```

The `portals` check reads the files in the `portals` scope (default
`**/*.md`; set `[scopes] portals` to include code files) and reports
`PORTAL DRIFT` for each portal whose name is a library file and whose text
differs from it. Portals with other names are left to mirrors. A library
file that no document marks is a REVIEW finding (`library file 'name'
is not shown in any file of the portals scope`). Edit the library
file, then rewrite the copies:

```sh
factcheck fix-portals AGENTS.md wiki/style-guide.md
```

`fix-portals` replaces only the lines between the markers and keeps the
markers, including any note on the opening one, so there is no need to
delete the old text first. To add a portal to a new page, write
the two markers with nothing between them and run `fix-portals` on the
page; it fills in the text. A file whose copies already match is left
unchanged. The `portals` check never writes, and nothing runs
`fix-portals` for you: a stale copy fails `factcheck check` until you
run the fixer.

A portal can be inside another one, but two portals cannot overlap: that is
a `BROKEN PORTAL` finding. To name one rule of a passage, put the rule in a
portal inside the passage's portal, and give it the outer name, a `.` and a
name for the rule, such as `write-plainly.lead-with-the-fact`. When a
library file contains the markers of another portal, its text
between them has to match that portal's own library file. If the two
differ, or if new text would leave a marker without its partner,
`fix-portals` says so, leaves the file as it was and exits 1.

A marker can name the file that its text comes from, as
`source="docs/blocks/x.md"` or as `-- from docs/blocks/x.md`. factcheck fills
from the library whatever the marker names. When the marker names another file
than the library's, this is deprecated: the `portals` check reports a REVIEW
finding, `fix-portals` says so for each such portal that it changes or
removes, also through a portal around it, and a later release will leave the
portal as it is, as version 2 of the specification does. Name the library file, remove the source from the marker,
or give the portal another name.

The library text is copied as written, so a portal inside a code file
needs a library file whose lines already carry that language's comment
leader.

Every file directly in the library whose name does not start with `.`
must be UTF-8 text; any other file there,
such as an image, is a `BAD PORTALS` finding. A document in the scope
that is not UTF-8 is still checked, but `fix-portals` will not rewrite it.

### Names from older versions

The `portals` check and everything around it had the word "block" before.
The old names still work, so a config, a hook or a CI job needs no change:

| old name | name now |
| --- | --- |
| check `blocks` | `portals` |
| fixer `fix-blocks` | `fix-portals` |
| `[blocks]` | `[portals]` |
| `[scopes] blocks` and `blocks-exclude` | `portals` and `portals-exclude` |
| pin selector `block = "name"` | `portal = "name"` |

A config with both names of a section or a scope is an error. The tags of
findings have only the new names, such as `PORTAL DRIFT` for `BLOCK DRIFT`,
so change a script that searches the output for a tag. The `block:` in a
marker is not an old name. Markers stay as they are.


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
an optional `end`, `heading` with an optional `level`, or `portal`.
`start` and `end` match any line that contains the text; each must match
exactly one line (`end` is searched after `start`), and the region
includes both lines. `heading` (with an optional `level`) selects a
section the same way a markdown renderer nests headings; a heading
inside a fenced code block is never matched. `portal` selects the lines
between two marker comments, described under [Text portals and
mirrors](#text-portals-and-mirrors). The `pins` check reports a hard
finding when a pin no longer resolves, when it matches more than one
place (AMBIGUOUS PIN; it never uses the first match), or when its
`contains` text is gone, so a pin whose region was moved or rewritten
fails the run instead of pointing at the wrong text. You can generate
pins from the current file (`--write` adds them to the config) and show
where existing pins resolve:

```sh
factcheck pin-gen README.md --id install-steps --heading Install
factcheck pin-gen README.md --id style-guide --portal write-plainly
factcheck pin-show              # one line per pin: "id file:lo-hi" and the region's first non-blank line
```

`pin-show` exits 1 when any pin does not resolve, so a script can
detect a pin that no longer points anywhere. Without `--contains`,
`pin-gen` sets the pin's `contains` to the region's first non-blank
line, or, for a `heading` pin, the first non-blank line under the
heading.

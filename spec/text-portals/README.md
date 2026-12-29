# Text portals, version 1

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

Status: final. A change to what this page requires gets a new version
number ([Versions](#versions)).

A text portal is a region of a text file, between two marker comments,
that shows a text kept somewhere else. The text it shows is its portal
source. A program can compare a portal with its source, and fill the
portal again when the two differ:

```md
<!-- block:write-plainly source="docs/blocks/write-plainly.md" -->

Lead with the instruction, then give the reason.

<!-- /block:write-plainly -->
```

This page defines the format for a person who writes a program that reads
or fills portals. "Must" marks what every such program does. The files in
[`cases/`](#test-cases) hold inputs with the results they must give.

## Lines

A program reads the file as UTF-8 text and splits it into lines. A line
ends at a line feed (U+000A) only, and a carriage return just before the
line feed is not part of the line. Line numbers start at 1.

"Space" on this page means a space (U+0020) or a tab (U+0009), and no
other character. A blank line is empty or holds only spaces.

## Markers

A marker takes one line, and has these parts in this order:

1. any number of spaces;
2. a comment leader;
3. any number of spaces;
4. `block:` in a start marker, or `/block:` in an end marker;
5. the name, which follows the colon directly and ends at a space, at the
   comment's closer or at the end of the line;
6. in a start marker, optionally [fields and a note](#fields-and-notes);
7. the comment's closer, if the comment has one. It may be on a later
   line. A program ignores the text after it.

The file's type decides which leaders count:

| file | leaders | closer |
| --- | --- | --- |
| markdown (`.md` or `.markdown`, in any case) | `<!--` | `-->` |
| any other file | `<!--` | `-->` |
| any other file | `/*` | `*/` |
| any other file | `#`, `//`, `;`, `--` | none; the comment ends with the line |

In markdown, `# block:x` is a heading, so it is not a marker.

A line where a space, the closer or the end of the line follows the colon
is not a marker. `# block: the edit has already happened` is an ordinary
comment.

### Fenced code in markdown

In a markdown file, a line inside a fenced code block is not a marker, so
a page can show the syntax. The fence rules are CommonMark's, applied to
one line at a time:

- A fence opens on a line with at most 3 space characters (U+0020) of
  indentation, followed by 3 or more backticks or 3 or more tildes. When
  it is made of backticks, the rest of the line has no backtick.
- It closes on a line with at most 3 space characters of indentation that
  holds the same character, at least as many times as the opening line,
  and then nothing but spaces.
- A fence that nothing closes runs to the end of the file.

Lists and block quotes are not taken into account, so a fence that is
indented by 4 or more, or that follows a `>`, does not count. Neither does
a code block made by indentation alone: a marker in one is a marker.

## Names

A name is one or more parts with a `.` between them. A part is made of
ASCII letters, ASCII digits, `_` and `-`, and it starts and ends with a
letter, a digit or `_`. Case matters.

| valid | not valid |
| --- | --- |
| `write-plainly`, `use-a-worktree.clean-up`, `_draft`, `2` | `-`, `x/y`, `a..b`, `.a`, `a-`, `café` |

A marker whose name is not valid is a `bad-name` error.

A name occurs in one start marker per file, also when one of the two
portals is inside another portal.

## Portals inside portals

A portal can be inside another one, to any depth. Two portals must not
overlap: one that starts inside another one also ends inside it.

A portal's parent is the innermost portal around it.

### Naming one rule of a text

A program sometimes has to name one part of a portal's text, for example
to replace one rule and keep the others. Put that part in a portal of its
own, inside the first one. Its name is the name of the portal around it, a
`.`, and a name for the part:

```md
<!-- block:use-a-worktree -->
Work in a worktree of your own.
<!-- block:use-a-worktree.clean-up -->
Remove only the worktree that you made.
<!-- /block:use-a-worktree.clean-up -->
<!-- /block:use-a-worktree -->
```

The name stays the same when the text of the rule changes. The prefix lets
two texts in one file each have a rule called `clean-up`.

A portal is a part of another one when it is inside it and its name starts
with the other's name and a `.`. A portal inside another one can also have
a name without that prefix, and is then a text of its own.

## Fields and notes

After the name, a start marker can have fields, then a note.

A field is `key="value"`, with a space before it. The key starts with a
lowercase ASCII letter, and holds lowercase ASCII letters, ASCII digits
and `-`. The value is any text without a `"`, and cannot contain the
comment's closer. A space, the closer or the end of the line follows the
second `"`. Everything from the first text that is not a field is the note.

The text after the name in an end marker has no meaning.

### The source

The source is the path of the file to edit in order to change the portal's
text. It is relative to the root of the repository and uses `/`. A start
marker can give it in two ways:

| form | example |
| --- | --- |
| the field `source` | `<!-- block:x source="docs/blocks/x.md" -->` |
| a note that starts with `-- from`, a space and a path | `<!-- block:x -- from docs/blocks/x.md; edit it there -->` |

In a note, the path has no space and no `;`, and is followed by a `;` or by
the end of the note. A path with one of these characters needs the field.

Any other note is text for people. It is valid and gives no source, for
example `-- copied from AGENTS.md` or `-- from the style guide`.

These are errors:

- The same key occurs twice (`bad-field`).
- `source=` is not followed by a value in `"`, or the value is empty
  (`bad-field`).
- The field and the note give two different paths (`conflicting-source`).

A program that only reads does not have to check that the source exists.

### Unknown fields

A program ignores a field with a key that it does not know, and keeps the
field when it writes the file. It does not report one as an error.

## Reading a file

A program reads the lines from the top and stops at the first error. It
must report the error and its line, and must not write to that file. It
can use other words for the error, as long as its documentation gives the
name from this table.

| error | when | line |
| --- | --- | --- |
| `bad-name` | a marker's name is not valid | the marker |
| `duplicate-name` | a start marker has the name of an earlier start marker | the second start marker |
| `end-without-start` | no portal with this name is open at an end marker | the end marker |
| `overlap` | a portal ends, and a portal that began before it ended inside it | the end marker of the later portal |
| `start-without-end` | the file ends while a portal is open | the start marker; the first one, if there are several |
| `bad-field` | see [The source](#the-source) | the marker |
| `conflicting-source` | see [The source](#the-source) | the marker |

A file without an error gives these facts for each portal: its name, the
lines of its text, its parent and its source. The text is the lines between
the two markers. A portal without lines is empty, and is valid.

## Comparing two texts

Two texts are equal when they have the same lines after these steps:

1. Remove the spaces at the end of each line.
2. Remove the blank lines at the start and at the end of the text.

Everything else counts, such as indentation and a blank line in the middle.

## The library

A library is a directory with one portal source per file. The portal
`write-plainly` shows the file whose name without the extension is
`write-plainly`, such as `write-plainly.md`. <!-- path-ok: an example name --> The extension is the part from
the last `.`, and every file has one, because names can contain a `.`.

- A program ignores files whose name starts with `.`, and subdirectories.
- Two files that give the same name are an error.
- A file that is not UTF-8 text is an error.
- A portal whose name has no file in the library is not an error, and a
  program that fills from the library leaves it as it is.

A program does not need a library to follow this page. The source can also
be a region of another file.

## Filling a portal

A program that fills a portal replaces its text with the source, as the
source is written. In a code file, the source therefore has to hold the
comment leaders.

- It must not change the markers or any line outside the portal.
- It keeps the blank lines at the edges of the old text. It can add one
  blank line at each edge when it fills an empty portal.
- It leaves a portal alone when the text is equal to the source.
- A source can contain portals. Afterwards, each portal that has a source
  must be equal to it, also one inside another. When two sources give
  different texts for the same inner portal, that is not possible, and the
  program must report an error and leave the file as it was.
- The new file must have no error from [Reading a file](#reading-a-file).
  Otherwise the program must report it and leave the file as it was.

Filling changes the line numbers of what follows, and of the portal around
the filled one. Read the file again before you use a line number.

## Versions

This is version 1. A file does not say which version it uses.

- A later version can add fields. A version 1 program ignores them.
- A later version must not change what a valid version 1 file means. A
  format that does needs another keyword than `block`.
- A correction that changes no requirement, such as a clearer sentence or
  another test case, keeps the version number.

## Test cases

A program follows this page when it passes the cases for what it does. The
files are JSON, and [`cases.schema.json`](cases.schema.json) is their JSON
Schema. Each file has the `version` of this page and a list of `cases`.

| file | input | expected |
| --- | --- | --- |
| [`cases/read.json`](cases/read.json) | `text`, and `format`: `markdown` or `code` | `portals`, or `error` with its name and `line` |
| [`cases/compare.json`](cases/compare.json) | `first` and `second` | `equal` |
| [`cases/fill.json`](cases/fill.json) | `text`, `format`, and `sources`: the text for each name | `result`, the whole new file, or `error`: `true` when the program must report an error and leave the file as it was |

In `portals`, `first` and `last` are the lines of the text. For an empty
portal, `first` is `last` + 1. `parent` and `source` are `null` when there
is none. The order of the portals has no meaning.

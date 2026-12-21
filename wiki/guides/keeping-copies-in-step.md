# Keeping copies in step

_Last modified: 2026-12-21_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

**An LLM wrote this page.** Claude wrote it, through the maintainer's
use of Claude Code, as it wrote the rest of the text in this
repository: the README, `AGENTS.md`, the skills, the wiki and the book.
The maintainer checks that it is factually correct and works to make it
more readable than most LLM-written text, but mistakes still slip
through, especially when the underlying model changes.

<!-- /block:llm-notice -->

This page helps choose among factcheck's four ways of keeping a passage
identical in several places, and covers what the book does not: writing
a generated region, blocks in code files, and the mistakes each
mechanism invites. The book's chapter
[Keeping copies in step](../../book/src/keeping-copies-in-step.md) runs
a block library, a mirror and a pin on a small repository; read it
first. The README's [Pins](../../README.md#pins) and
[Marked blocks and mirrors](../../README.md#marked-blocks-and-mirrors)
sections list every setting.

## Contents

- [Quick facts](#quick-facts)
- [Choosing a mechanism](#choosing-a-mechanism)
- [Writing a generated region](#writing-a-generated-region)
- [Blocks in code files](#blocks-in-code-files)
- [Mistakes the checks report](#mistakes-the-checks-report)
- [How this repository uses them](#how-this-repository-uses-them)
## Quick facts

- Many copies of one passage: block library (`[blocks] dir`, check
  `blocks`, fixer `fix-blocks <files>`).
- One original region and one copy: mirror (`[[mirrors]]`, check
  `mirrors`, fixer `fix-mirrors <id|all>`).
- Text derived from the repository: generated region (a plugin calls
  `genregions.register`; check `generated`, fixer
  `fix-generated <pages>`).
- A region something outside the docs refers to: pin (`[[pins]]`,
  check `pins`, tools `pin-gen`, `pin-show`).
- A required copy on every page of a scope needs a check of its own; this
  repository's is `plugins/required_blocks.py`.
- `restatement` skips marked blocks and generated regions, because the
  checks above own them.

## Choosing a mechanism

| You have | Use | Edit | Then run |
|---|---|---|---|
| a passage repeated in many files | block library | the library file | `factcheck fix-blocks <files>` |
| a passage with one natural home and one copy | mirror | the source region | `factcheck fix-mirrors <id>` |
| text derived from the repository, such as a list of files | generated region | the source the plugin reads | `factcheck fix-generated <pages>` |
| a region a test or script refers to | pin | nothing; fix the pin when it breaks | `factcheck pin-show` |

A block library and a mirror both compare marked blocks, and they differ
in where the original lives. A library file holds no markers and appears
on no page, so every page carries an equal copy. A mirror's source is a
region of a real page, which suits a passage written for that page and
quoted once elsewhere. When a mirrored passage gains a third copy, move
it to the library; each mirror compares one pair, so three copies take
two mirrors pointing at the same source.

## Writing a generated region

A generated region is rendered by a plugin from facts it reads in the
repository, so the copy has no hand-written original. This plugin keeps
a table of the scripts under `scripts/` on the README, with a
hand-written description column:

```python
"""A generated table of the scripts under scripts/, one row per script."""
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

List the plugin under `[plugins] load`, put the two marker lines on the
page, and run `fix-generated`:

```md
<!-- generated:scripts-table -->
<!-- /generated -->
```

The fixer fills the region, and the `generated` check then fails until
every hand-written cell is filled in (`EMPTY HAND CELL`). When a script
is added, the check reports `STALE GENERATED`; `fix-generated` adds
the row and keeps the other rows' descriptions.

- **Use the key cell's text as the row id.** A hand cell is carried over
  when the old row's key cell equals the row id, or contains it as a
  whole word of letters, digits, `_` and `-`. A row id such as
  `build.sh` matches neither `` `scripts/build.sh` ``, so every <!-- path-ok: example names from the plugin above -->
  regeneration drops that row's description; `fix-generated` prints a
  `dropped` line for each.
- **Raise `GenError` when the source is missing.** The check reports it,
  where an empty table would pass.
- `factcheck.genregions` is used by this repository's plugins and by
  consumers', but `AGENTS.md` does not list it among the public API
  modules, so its signatures may change without notice.
  `Block`, in the same module, renders a region that is not a table.

## Blocks in code files

A marked block works in any text file. In code, the marker follows the
language's comment leader: `# block:name` and `# /block:name` in
Python, shell or TOML, `// block:name` in C. In markdown only the
`<!--` form counts, because `# block:name` there is a heading.

- Add code files to the `blocks` scope (`[scopes] blocks`); its
  default holds markdown only.
- The library text is copied as written, so a library file for a block
  in code must carry the comment leader on every line.
- A file that is not UTF-8 is still checked, but `fix-blocks` does not
  rewrite it.

## Mistakes the checks report

- **A block name used twice in one file.** Names are unique per file;
  the second start marker is an `AMBIGUOUS BLOCK` finding.
- **A heading selector in a mirror.** A heading or `start`/`end`
  selector includes its boundary lines, so the source's heading must
  match the target's too. Use `block` on both sides.
- **A library file no page marks.** The `blocks` check reports an
  `UNUSED BLOCK` REVIEW finding; delete the file or mark the passage.
- **A pin whose selector matches two places.** It resolves to nothing,
  not to the first match, and `pins` reports it.
- **A copy edited in place.** The next fixer run overwrites it. Edit the
  library file, the mirror's source or the generated region's source.

## How this repository uses them

- The LLM notice at the top of every wiki page, book chapter and the
  README is the library block `.agents/blocks/llm-notice.md`, and
  `plugins/required_blocks.py` fails a page that lacks it.
- The README's checks tables, the wiki's skills index and its
  recent-pages tables are generated regions, rendered by the plugins
  under `plugins/`.
- nixos-configs keeps its `AGENTS.md` "Write plainly" section and a copy
  in its wiki's writing style guide in step with a mirror.

See also: [writing a plugin](writing-a-plugin.md) ·
[guides index](00-INDEX.md)

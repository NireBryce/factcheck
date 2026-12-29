"""blocks: every marked block whose name is a file in the block library
holds that file's text, so documents can repeat a passage from the library
and a copy that no longer matches it is reported.

The library is the directory `[blocks] dir`; each file in it (not in
subdirectories) is one block, named by its filename without the
extension: `docs/blocks/write-plainly.md` is block `write-plainly`. A
document includes it by marking a region with `<!-- block:write-plainly -->`
and `<!-- /block:write-plainly -->` (factcheck/markers.py). The check
reads the files in the `blocks` scope (default `**/*.md`, set under
`[scopes]`), skipping the library itself. Blocks are compared with blank
edge lines and trailing whitespace ignored. The check ignores a block whose
name is not in the library, because a mirror (checks/mirrors.py) may use
it. A library file that no document includes is a REVIEW finding. A library
file that is not UTF-8 text is a BAD BLOCKS finding; a document that is not
UTF-8 is checked but never rewritten. `factcheck fix-blocks <file...>`
rewrites the named files' blocks from the library; the check never writes.
"""
from pathlib import Path, PurePosixPath

from ..findings import Finding
from ..fixers import fixer
from ..markers import MarkerError, body, is_markdown, scan, splice, trimmed
from .mirrors import around, first_difference
from ..registry import check
from ..textfile import read_text, split_lines


class LibraryError(ValueError):
    """The `[blocks]` settings cannot be used; reported as BAD BLOCKS."""


def library(root, cfg):
    """(library dir relative to root, {name: text}), or (None, {}) when no
    library is configured."""
    section = cfg.section('blocks')
    directory = section.get('dir')
    if directory is None:
        return None, {}
    if not isinstance(directory, str) or not directory:
        raise LibraryError("[blocks] dir must be a non-empty string")
    path = root / directory
    if not path.is_dir():
        raise LibraryError(f"[blocks] dir {directory!r} is not a directory")
    texts, sources = {}, {}
    for file in sorted(path.iterdir()):
        if not file.is_file() or file.name.startswith('.'):
            continue
        name = file.stem
        if name in texts:
            raise LibraryError(f"block {name!r} is defined twice in the "
                               f"library: {sources[name]} and {file.name}")
        try:
            lines = split_lines(read_text(file))
        except UnicodeDecodeError:
            raise LibraryError(f"block library file {file.name} is not "
                               f"UTF-8 text; the library holds only "
                               f"text blocks") from None
        lo, hi = trimmed(lines, 1, len(lines))
        texts[name] = body(lines, lo, hi)
        sources[name] = file.name
    return PurePosixPath(directory).as_posix().rstrip('/'), texts


def _in_library(rel, library_dir):
    return rel == library_dir or rel.startswith(library_dir + '/')


def _drift(rel, text, texts):
    """(findings, stale, names) for one document. `names` is the set of
    library block names the document marks, which check_blocks uses to
    find unused library files. `stale` is [(name, lo, hi)] of
    library blocks whose text differs, in the trimmed line range the fixer
    rewrites."""
    try:
        found = scan(text, is_markdown(rel))
    except MarkerError as error:
        tag = 'AMBIGUOUS BLOCK' if error.tag == 'AMBIGUOUS' else 'BROKEN BLOCK'
        return [Finding(tag, rel, str(error))], [], set()
    lines = split_lines(text)
    findings, stale = [], []
    for name, (lo, hi) in found.items():
        if name not in texts:
            continue
        lo, hi = trimmed(lines, lo, hi)
        copy = body(lines, lo, hi)
        if copy != texts[name]:
            offset, column, library_line, copy_line = first_difference(
                texts[name], copy)
            findings.append(Finding(
                'BLOCK DRIFT', rel,
                f"block {name!r} (lines {lo}-{hi}) differs from the library "
                f"file, first at block line {offset} column {column} "
                f"(library {around(library_line, column)!r}, here "
                f"{around(copy_line, column)!r}); edit the library file, "
                f"then run `factcheck fix-blocks {rel}`"))
            stale.append((name, lo, hi))
    return findings, stale, set(found) & set(texts)


@check('blocks', order=107,
       reads={'blocks': ('dir',)})
def check_blocks(root, cfg):
    """Reports nothing when `[blocks] dir` is not set."""
    try:
        library_dir, texts = library(root, cfg)
    except LibraryError as error:
        return [Finding('BAD BLOCKS', str(cfg.source or 'config'),
                        str(error))]
    if library_dir is None:
        return []
    findings, used = [], set()
    for path in cfg.scope('blocks'):
        rel = path.relative_to(root).as_posix()
        if _in_library(rel, library_dir):
            continue
        # Markers are ASCII, so a document that is not UTF-8 is still
        # scanned; fix-blocks refuses to write such a file.
        doc_findings, _stale, names = _drift(
            rel, path.read_text(encoding='utf-8', errors='replace'), texts)
        findings += doc_findings
        used |= names
    for name in sorted(set(texts) - used):
        findings.append(Finding(
            'UNUSED BLOCK', library_dir,
            f"library block {name!r} is not marked in any file of the "
            f"blocks scope", review=True))
    return findings


def _outermost(stale):
    """The stale blocks that are not inside another stale one, in the order
    of the document."""
    chosen, end = [], 0
    for name, lo, hi in sorted(stale, key=lambda item: item[1]):
        if lo > end:
            chosen.append((name, lo, hi))
            end = max(hi, lo)
    return chosen


def _rewritten(rel, text, texts):
    """(text, written, problems): the document with its stale blocks
    rewritten, the names of those blocks, and why it must not be written.
    `problems` is empty when every block now matches the library.

    It writes the outermost stale blocks together and reads the document
    again, because writing a block changes the lines of a block around it,
    and can write or remove a block inside it. Together, because a nested
    block that moved from one to another is on the page twice in between."""
    written, last = [], []
    while True:
        findings, stale, _names = _drift(rel, text, texts)
        broken = [finding for finding in findings
                  if finding.tag != 'BLOCK DRIFT']
        if broken and written:
            return text, written, [
                f"fix-blocks: {rel}: not rewriting the file, because the "
                f"library text of {', '.join(map(repr, last))} would break "
                f"its markers: {broken[0].message}"]
        if broken:
            return text, written, broken
        chosen = _outermost(stale)
        again = [name for name, _lo, _hi in chosen if name in written]
        if again:
            # Writing a block that is nested with this one changed it back.
            return text, written, [
                f"fix-blocks: {rel}: not rewriting the file, because the "
                f"library file of {again[0]!r} does not agree with that of "
                f"{_nested_with(again[0], last, text, rel)!r}, and one of "
                f"these blocks is inside the other. Give the inner one the "
                f"same text in both library files"]
        if not chosen:
            return text, written, []
        # From the bottom up, so that the lines of the others stay correct.
        for name, lo, hi in reversed(chosen):
            new_body = texts[name]
            if lo > hi and is_markdown(rel):
                new_body = f"\n{new_body}\n"
            text = splice(text, lo, hi, new_body)
        last = [name for name, _lo, _hi in chosen]
        written += last


def _nested_with(name, others, text, rel):
    """The first of `others` that is inside block `name` or around it."""
    found = scan(text, is_markdown(rel))
    lo, hi = found[name]
    return next(other for other in others if other in found
                and (lo <= found[other][0] <= hi or found[other][0] <= lo
                     <= found[other][1]))


@fixer('fix-blocks')
def fix_blocks(root, cfg, files):
    """Rewrites the named files' library blocks from the block library; the
    `blocks` check only reports them. Prints each file it rewrote. Returns
    1 when a file has broken markers, is not UTF-8 text, or has blocks that
    cannot all match the library, and still rewrites the other files;
    returns 2 at once on a bad config or a missing file."""
    try:
        library_dir, texts = library(root, cfg)
    except LibraryError as error:
        print(f"fix-blocks: {error}")
        return 2
    if library_dir is None:
        print("fix-blocks: no [blocks] dir configured")
        return 2
    root = Path(root).resolve()
    status = 0
    for name in files:
        path = (Path(name) if Path(name).is_absolute()
                else Path.cwd() / name).resolve()
        if not path.is_file() or not path.is_relative_to(root):
            print(f"fix-blocks: {name} is not a file under {root}")
            return 2
        rel = path.relative_to(root).as_posix()
        try:
            text = read_text(path)
        except UnicodeDecodeError:
            print(f"fix-blocks: {rel} is not UTF-8 text; not rewriting it")
            status = 1
            continue
        text, written, problems = _rewritten(rel, text, texts)
        if problems:
            for problem in problems:
                print(problem)
            status = 1
            continue
        if written:
            path.write_text(text, encoding='utf-8')
            print(f"updated  {rel} ({', '.join(written)})")
    return status

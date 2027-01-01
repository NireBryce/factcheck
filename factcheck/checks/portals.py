"""portals: every text portal whose name is a file in the portal library
holds that file's text, so documents can repeat a passage from the library
and a copy that no longer matches it is reported.

The library is the directory `[portals] dir`; each file in it (not in
subdirectories) is the source of one portal, named by its filename without
the extension: `docs/portals/write-plainly.md` is the source of portal
`write-plainly`. A document shows it by marking a region with
`<!-- block:write-plainly -->` and `<!-- /block:write-plainly -->`
(factcheck/markers.py). The check reads the files in the `portals` scope
(default `**/*.md`, set under `[scopes]`), skipping the library itself.
Texts are compared with blank edge lines and trailing whitespace ignored.
The check ignores a portal whose name is not in the library, because a
mirror (checks/mirrors.py) may use it. A library file that no document shows
is a REVIEW finding. A library file that is not UTF-8 text is a BAD PORTALS
finding; a document that is not UTF-8 is checked but never rewritten.
`factcheck fix-portals <file...>` fills the named files' portals from the
library, and a leading `dry-run` word prints what it would fill; the
check never writes.

A portal can name its source in its marker. When that is another file than
the library's, factcheck still fills the portal from the library, and says
that this is deprecated: the check with a REVIEW finding, and the fixer with
a line about each such portal that it rewrites. Version 2 of the text portal
specification leaves such a portal as it is, also inside a portal that is
filled, so that another program can fill it in the same file.

This check was called `blocks`, and its settings and fixer had that word
too. factcheck/oldnames.py keeps the old names working.
"""
import os
from pathlib import Path, PurePosixPath

from ..findings import Finding
from ..fixers import fixer
from ..markers import (MarkerError, body, is_markdown, read, scan, splice,
                       trimmed)
from .mirrors import around, first_difference
from ..registry import check
from ..textfile import read_text, split_lines, write_text


class LibraryError(ValueError):
    """The `[portals]` settings cannot be used; reported as BAD PORTALS."""


def library(root, cfg):
    """(library dir relative to root, {name: text}), or (None, {}) when no
    library is configured."""
    section = cfg.section('portals')
    directory = section.get('dir')
    if directory is None:
        return None, {}
    if not isinstance(directory, str) or not directory:
        raise LibraryError("[portals] dir must be a non-empty string")
    path = root / directory
    if not path.is_dir():
        raise LibraryError(f"[portals] dir {directory!r} is not a directory")
    texts, sources = {}, {}
    for file in sorted(path.iterdir()):
        if not file.is_file() or file.name.startswith('.'):
            continue
        name = file.stem
        if name in texts:
            raise LibraryError(f"portal {name!r} has two sources in the "
                               f"library: {sources[name]} and {file.name}")
        try:
            lines = split_lines(read_text(file))
        except UnicodeDecodeError:
            raise LibraryError(f"portal library file {file.name} is not "
                               f"UTF-8 text; the library holds only "
                               f"text") from None
        lo, hi = trimmed(lines, 1, len(lines))
        texts[name] = body(lines, lo, hi)
        sources[name] = file.name
    return PurePosixPath(directory).as_posix().rstrip('/'), texts


def _in_library(rel, library_dir):
    return rel == library_dir or rel.startswith(library_dir + '/')


def _is_library_file(root, library_dir, name, source):
    """Whether the path `source` of a marker is the library file of `name`,
    by whichever path or link. A library has one file for each name."""
    try:
        return any(os.path.samefile(root / source, file)
                   for file in (root / library_dir).iterdir()
                   if file.stem == name and not file.name.startswith('.'))
    except (OSError, ValueError):
        # The source does not exist, or cannot be looked at.
        return False


def _other_sources(root, library_dir, rel, text):
    """{name: (source, text)} of the portals whose marker names another file
    than the library's file for their name. {} when the markers are broken,
    which `_drift` reports."""
    try:
        found = read(text, is_markdown(rel))
    except MarkerError:
        return {}
    lines = split_lines(text)
    return {name: (portal.source,
                   body(lines, *trimmed(lines, portal.lo, portal.hi)))
            for name, portal in found.items()
            if portal.source is not None
            and not _is_library_file(root, library_dir, name, portal.source)}


def _deprecated(name, source, library_dir):
    return (f"portal {name!r} names the source {source!r}, which is not its "
            f"file in the library {library_dir}, and factcheck writes the "
            f"library's text there. This is deprecated: a later release will "
            f"leave such a portal as it is. Name the library file in the "
            f"marker, remove the source from it, or give the portal another "
            f"name")


def _drift(rel, text, texts):
    """(findings, stale, names) for one document. `names` is the set of
    names of library files that the document shows, which check_portals uses to
    find unused library files. `stale` is [(name, lo, hi)] of
    portals whose text differs from their source, in the trimmed line range the fixer
    rewrites."""
    try:
        found = scan(text, is_markdown(rel))
    except MarkerError as error:
        tag = 'AMBIGUOUS PORTAL' if error.tag == 'AMBIGUOUS' else 'BROKEN PORTAL'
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
                'PORTAL DRIFT', rel,
                f"portal {name!r} (lines {lo}-{hi}) differs from its library "
                f"file, first at portal line {offset} column {column} "
                f"(library {around(library_line, column)!r}, here "
                f"{around(copy_line, column)!r}); edit the library file, "
                f"then run `factcheck fix-portals {rel}`"))
            stale.append((name, lo, hi))
    return findings, stale, set(found) & set(texts)


@check('portals', order=107,
       reads={'portals': ('dir',)})
def check_portals(root, cfg):
    """Reports nothing when `[portals] dir` is not set."""
    try:
        library_dir, texts = library(root, cfg)
    except LibraryError as error:
        return [Finding('BAD PORTALS', str(cfg.source or 'config'),
                        str(error))]
    if library_dir is None:
        return []
    findings, used = [], set()
    for path in cfg.scope('portals'):
        rel = path.relative_to(root).as_posix()
        if _in_library(rel, library_dir):
            continue
        # Markers are ASCII, so a document that is not UTF-8 is still
        # scanned; fix-portals refuses to write such a file.
        text = path.read_text(encoding='utf-8', errors='replace')
        doc_findings, _stale, names = _drift(rel, text, texts)
        findings += doc_findings
        findings += [
            Finding('PORTAL SOURCE', rel,
                    _deprecated(name, source, library_dir), review=True)
            for name, (source, _text) in _other_sources(
                root, library_dir, rel, text).items() if name in texts]
        used |= names
    for name in sorted(set(texts) - used):
        findings.append(Finding(
            'UNUSED PORTAL', library_dir,
            f"library file {name!r} is not shown in any file of the "
            f"portals scope", review=True))
    return findings


def _outermost(stale):
    """The stale portals that are not inside another stale one, in the order
    of the document."""
    chosen, end = [], 0
    for name, lo, hi in sorted(stale, key=lambda item: item[1]):
        if lo > end:
            chosen.append((name, lo, hi))
            end = max(hi, lo)
    return chosen


def _rewritten(rel, text, texts):
    """(text, written, problems): the document with its stale portals
    rewritten, the names of those portals, and why it must not be written.
    `problems` is empty when every portal now matches the library.

    It writes the outermost stale portals together and reads the document
    again, because writing a portal changes the lines of a portal around it,
    and can write or remove a portal inside it. Together, because a nested
    portal that moved from one to another is on the page twice in between."""
    written, last = [], []
    while True:
        findings, stale, _names = _drift(rel, text, texts)
        broken = [finding for finding in findings
                  if finding.tag != 'PORTAL DRIFT']
        if broken and written:
            return text, written, [
                f"fix-portals: {rel}: not rewriting the file, because the "
                f"library text of {', '.join(map(repr, last))} would break "
                f"its markers: {broken[0].message}"]
        if broken:
            return text, written, broken
        chosen = _outermost(stale)
        again = [name for name, _lo, _hi in chosen if name in written]
        if again:
            # Writing a portal that is nested with this one changed it back.
            return text, written, [
                f"fix-portals: {rel}: not rewriting the file, because the "
                f"library file of {again[0]!r} does not agree with that of "
                f"{_nested_with(again[0], last, text, rel)!r}, and one of "
                f"these portals is inside the other. Give the inner one the "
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
    """The first of `others` that is inside portal `name` or around it."""
    found = scan(text, is_markdown(rel))
    lo, hi = found[name]
    return next(other for other in others if other in found
                and (lo <= found[other][0] <= hi or found[other][0] <= lo
                     <= found[other][1]))


USAGE = "usage: factcheck fix-portals [dry-run] <file.md> [file.md ...]\n"


@fixer('fix-portals', usage=USAGE)
def fix_portals(root, cfg, files):
    """Rewrites the named files' portals from the portal library; the
    `portals` check only reports them. A leading `dry-run` word prints
    what it would rewrite and writes nothing. Prints each file it
    rewrote. Returns 1 when a file has broken markers, is not UTF-8 text,
    or has portals that cannot all match the library, and still rewrites
    the other files; returns 2 at once on a bad config or a missing
    file."""
    files = list(files)
    dry_run = files[0] == 'dry-run'
    if not dry_run and 'dry-run' in files:
        # A misplaced word must not turn a preview into a write.
        print(USAGE, end='')
        return 2
    if dry_run:
        files = files[1:]
        if not files:
            print(USAGE, end='')
            return 2
    try:
        library_dir, texts = library(root, cfg)
    except LibraryError as error:
        print(f"fix-portals: {error}")
        return 2
    if library_dir is None:
        print("fix-portals: no [portals] dir configured")
        return 2
    root = Path(root).resolve()
    status, seen = 0, set()
    for name in files:
        path = (Path(name) if Path(name).is_absolute()
                else Path.cwd() / name).resolve()
        if not path.is_file() or not path.is_relative_to(root):
            print(f"fix-portals: {name} is not a file under {root}")
            return 2
        if path in seen:
            continue
        seen.add(path)
        rel = path.relative_to(root).as_posix()
        try:
            text = read_text(path)
        except UnicodeDecodeError:
            print(f"fix-portals: {rel} is not UTF-8 text; not rewriting it")
            status = 1
            continue
        before = _other_sources(root, library_dir, rel, text)
        text, written, problems = _rewritten(rel, text, texts)
        if problems:
            for problem in problems:
                print(problem)
            status = 1
            continue
        if written:
            if not dry_run:
                write_text(path, text)
            print(f"{'would update' if dry_run else 'updated'}  {rel} "
                  f"({', '.join(written)})")
            if dry_run:
                for portal in dict.fromkeys(written):
                    print(f"--- {portal}")
                    print(texts[portal])
            # A portal around such a one changes or removes it too.
            after = _other_sources(root, library_dir, rel, text)
            for portal, (source, old) in sorted(before.items()):
                if after.get(portal, (None, None))[1] != old:
                    print(f"fix-portals: {rel}: "
                          f"{_deprecated(portal, source, library_dir)}")
    return status

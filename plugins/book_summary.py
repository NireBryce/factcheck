"""book-summary: the mdBook under `[book-summary] src` lists every chapter,
and its prose carries no ISO dates.

mdBook builds the book's table of contents from `SUMMARY.md` and renders
only the chapters it links. It leaves out a chapter file that
`SUMMARY.md` does not link and prints no warning, so without this check a
page could be written, reviewed and merged but never published. This check
reports each such file (BOOK UNLISTED). A `SUMMARY.md` link to a missing
file is left to the `links` check, which reads `SUMMARY.md` as part of
the `docs` scope; `create-missing = false` in `book.toml` makes the
mdBook build fail on one too.

A date in a chapter's prose, such as "as of 2026-12-21", is true on the
day it is written and wrong later, and the book has no date line that
would show its age. So a YYYY-MM-DD date outside code is a finding (BOOK
DATE); point at the file or command that answers the question instead.
A line that has to carry one takes `<!-- date-ok: reason -->`. Dates in
fenced blocks and inline code are example text and are not checked.

    [book-summary]
    src = "book/src"

With no `src` the check reports nothing: this repository's config sets
it. Fixture tests: tests/test_book_summary.py.
"""
import re
from urllib.parse import unquote

from factcheck.findings import Finding
from factcheck.mdcore.links import destination, link_targets, prose
from factcheck.registry import check
from factcheck.textfile import read_text, split_lines

DATE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b')
DATE_OK = re.compile(r'<!--\s*date-ok:[^>]*-->')
SEE_UNLISTED = ("mdBook builds only the chapters SUMMARY.md links: add the "
                "chapter to SUMMARY.md, or delete the file")
SEE_DATE = ("a date in book prose goes stale: point at the file or command "
            "that answers it, or mark the line <!-- date-ok: reason -->")


def _listed(summary):
    """The chapter paths SUMMARY.md links, relative to the book's src."""
    listed = set()
    for match in link_targets(read_text(summary)):
        target = unquote(destination(match.group(1)).split('#', 1)[0])
        if target:
            listed.add((summary.parent / target).resolve())
    return listed


@check('book-summary', reads={'book-summary': ('src',)})
def check_book_summary(root, cfg):
    src_setting = cfg.section('book-summary').get('src')
    if not src_setting:
        return []
    src = root / src_setting
    summary = src / 'SUMMARY.md'
    if not summary.is_file():
        return [Finding('BOOK SUMMARY', str(summary),
                        'the book has no SUMMARY.md, so mdBook cannot build it')]
    listed = _listed(summary)
    findings = []
    # Every markdown file under src, not a scope's files: an unlisted
    # chapter is often one no scope names yet. Symlinks are skipped here,
    # as the shared scope walker skips them (factcheck/config.py).
    for chapter in sorted(src.rglob('*.md')):
        if chapter == summary or chapter.is_symlink():
            continue
        if chapter.resolve() not in listed:
            findings.append(Finding(
                'BOOK UNLISTED', str(chapter),
                'SUMMARY.md does not link this chapter, so the built book '
                'leaves it out', see=SEE_UNLISTED))
        text = read_text(chapter)
        original_lines = split_lines(text)
        for number, line in enumerate(split_lines(prose(text)), 1):
            if DATE_OK.search(original_lines[number - 1]):
                continue
            for match in DATE.finditer(line):
                findings.append(Finding(
                    'BOOK DATE', f'{chapter}:{number}',
                    f'{match.group(0)} in prose', see=SEE_DATE))
    return findings

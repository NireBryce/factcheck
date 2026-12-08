#!/usr/bin/env python3
"""Rank wiki/ sections that look like resolved-incident narrative: the
kind wiki/meta/styleguide.md ("Where a page goes") says belongs in a
`<name>-history.md` companion rather than on the live page. Skill
`wiki-history-sweep` is the procedure; this is only its first step.

Reporting only: it never fails and never writes. What qualifies is a
judgement no regex can make. The styleguide's test is

    does understanding the CURRENT behaviour require this paragraph,
    or only understanding how it came to be that way?

and only the second kind moves. A section can be all past tense and dates
and still be a live mechanism explained through its discovery, so expect
most of the list to be wrong. It is a reading list, not a work queue.

Usage:
    wiki/meta/scripts/history_candidates.py              # everything scoring > 0
    wiki/meta/scripts/history_candidates.py --min 3      # only stronger hits
    wiki/meta/scripts/history_candidates.py --page wiki/meta/styleguide.md

Adapted from nixos-configs' wiki/meta/scripts/history_candidates.py.
"""
import argparse
import pathlib
import re
import sys

# Phrases that mark a section as being ABOUT something finished, weighted by
# how rarely they show up in prose describing a live setting. A self-applied
# "(historical)" label is near-conclusive; a bare date is nearly worthless on
# its own in a wiki whose house style dates every verified claim.
MARKERS = [
    (5, 'self-labelled historical', re.compile(r'\(historical\)', re.I)),
    (4, 'retired', re.compile(r'\bretired\b', re.I)),
    (4, 'superseded', re.compile(r'\bsuperseded\b', re.I)),
    (3, 'no longer X', re.compile(
        r'\bno longer (?:in use|used|needed|applies|exists)\b', re.I)),
    (2, 'used to', re.compile(r'\bused to\b', re.I)),
    (2, 'since removed', re.compile(r'\bsince (?:removed|deleted|dropped)\b', re.I)),
    (2, 'was removed', re.compile(r'\bwas removed\b', re.I)),
    (2, 'the original plan', re.compile(
        r'\bthe original (?:plan|design|constraint|shape)\b', re.I)),
    (1, 'now has its own', re.compile(r'\bnow (?:has|have|its own|each)\b', re.I)),
    (1, 'dated', re.compile(r'20\d{2}-\d{2}-\d{2}')),
]

# A heading that says so outright. These bypass KEEPERS: a section titled
# "... (historical)" or "3. Done -- ..." is the page saying what it is, and
# a "confirmed live" inside it describes the finished work. Without this
# the two cancel out and a Done item scores below a pending one.
CONCLUSIVE = [
    (6, 'heading: historical', re.compile(r'\(historical\)', re.I)),
    (6, 'heading: retired', re.compile(r'^\s*retired\b', re.I)),
    (6, 'heading: Done', re.compile(r'^\s*\d+\.\s*Done\b', re.I)),
    # ...and one that says so only at the end ("... -- done").
    (6, 'heading: ends done', re.compile(r'[-—:,]\s*done\.?\s*$', re.I)),
]

# Counter-markers: phrasing that says the paragraph still justifies a live
# setting. These SUBTRACT, because the conservative rule is keep-by-default.
KEEPERS = [
    (3, 'still applies', re.compile(
        r'\bstill (?:live|applies|true|the case|relevant)\b', re.I)),
    (3, 'confirmed live', re.compile(r'\bconfirmed live\b', re.I)),
    (2, 'the fix is', re.compile(r'\bthe fix is\b', re.I)),
    (2, 'still open', re.compile(r'\bstill open\b', re.I)),
    (2, 'currently', re.compile(r'\bcurrently\b', re.I)),
]

SKIP = re.compile(r'-for-agents\.md$|-history\.md$|agent-lessons-learned|^wiki/history\.md$')
HEADING = re.compile(r'^(##+) (.+)$', re.M)


def sections(text):
    """(heading, body, start_line) per `##`-or-deeper section. The preamble
    before the first heading is not a section -- nothing above the first
    `##` is ever a candidate to move."""
    marks = list(HEADING.finditer(text))
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        yield mark.group(2).strip(), text[mark.start():end], text[:mark.start()].count('\n') + 1


def score(heading, body):
    hits, total = [], 0
    for weight, label, rx in MARKERS:
        hit_count = len(rx.findall(body))
        if hit_count:
            total += weight * min(hit_count, 3)
            hits.append(label)
        if rx.search(heading):
            total += weight
    conclusive = False
    for weight, label, rx in CONCLUSIVE:
        if rx.search(heading):
            total += weight
            hits.append(label)
            conclusive = True
    if not conclusive:
        for weight, label, rx in KEEPERS:
            if rx.search(body):
                total -= weight
                hits.append('-' + label)
    return max(total, 0), hits


def destination(path, root):
    """The companion a section on `path` would move to, `<page>-history.md`
    beside it, and whether that file exists yet."""
    cand = path.with_name(path.stem + '-history.md')
    return cand, (root / cand).exists()


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--min', type=int, default=1, help='minimum score to list')
    ap.add_argument('--page', help='only this page')
    ap.add_argument('--root', type=pathlib.Path,
                    default=pathlib.Path(__file__).resolve().parents[3],
                    help='repository root (default: this script\'s repo)')
    args = ap.parse_args()

    root = args.root.resolve()
    pages = ([root / args.page] if args.page
             else sorted(page for page in (root / 'wiki').rglob('*.md')
                         if not SKIP.search(page.relative_to(root).as_posix())))

    rows = []
    for page in pages:
        if not page.exists():
            print(f"no such page: {page}", file=sys.stderr)
            return 2
        text = page.read_text()
        for heading, body, line in sections(text):
            if heading in ('Contents', 'See also'):
                continue
            page_score, hits = score(heading, body)
            if page_score >= args.min:
                rows.append((page_score, page.relative_to(root), line, heading,
                             body.count('\n'), hits))

    rows.sort(key=lambda row: -row[0])
    if not rows:
        print("no candidate sections")
        return 0

    for page_score, rel, line, heading, lines, hits in rows:
        dest, exists = destination(rel, root)
        where = f"-> {dest.name}{'' if exists else ' (would be new)'}"
        print(f"[{page_score:>2}] {rel}:{line}  ({lines} lines)  {where}")
        print(f"     {heading}")
        print(f"     markers: {', '.join(sorted(set(hits))) or '-'}")
    print(f"\n{len(rows)} candidate sections. Reporting only -- most of these "
          f"should NOT move.\nRead the script's docstring and skill "
          f"`wiki-history-sweep` before touching any of them.")
    return 0


if __name__ == '__main__':
    sys.exit(main())

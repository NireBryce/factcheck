#!/usr/bin/env python3
"""Rank wiki/ pages by edit churn, to catch a page turning into
hand-maintained toil: a claim that someone has to remember to touch on
every unrelated change nearby, until the upkeep outweighs what the claim
tells a reader that the source doesn't. The usual fix is to delete the
claim and point at the source, or to make it a generated region.

This is not a pass/fail check: churn is a heuristic
that needs a human to look at *why* a page keeps changing (an actively
evolving system legitimately churns; a page hand-tracking a number that
drifts every time something nearby changes churns for a worse reason, and
those two look identical in a commit count alone). It only ranks and prints;
nothing here fails a build or blocks a commit.

    wiki_churn.py [repo-root] [--since DATE] [--top N] [--min-commits N]

--since DATE       Only count commits on/after DATE (git's own date syntax,
                    e.g. 2026-08-01 or "3 weeks ago"). Default: full history.
--top N            Print only the N highest-churn pages. Default: 15.
--min-commits N    Omit pages touched fewer than N times -- a page edited
                    once or twice isn't churning, it's just recent.
                    Default: 2.

Limitation, deliberate: run with --no-renames, so a file that got renamed
mid-history shows as two separate lower counts (its old name and its new
one) rather than one merged one. `git log --follow` only tracks a single
path at a time, which doesn't compose with walking the whole history once
for every file in one pass -- and this is a heuristic ranking tool, not an
audit, so an undercount on the rare renamed page is an acceptable trade for
one fast `git log` call instead of one per file.

Adapted from nixos-configs' wiki/meta/scripts/wiki_churn.py.
"""
import argparse
import pathlib
import re
import subprocess
import sys
from collections import defaultdict

COMMIT_LINE = re.compile(r'^@@(?P<hash>[0-9a-f]+) (?P<date>\d{4}-\d{2}-\d{2})$')
NUMSTAT_LINE = re.compile(r'^(?P<added>\d+|-)\t(?P<deleted>\d+|-)\t(?P<path>.+)$')


def repo_root(argv):
    if len(argv) > 1 and not argv[1].startswith('-'):
        return pathlib.Path(argv[1]).resolve()
    return pathlib.Path(__file__).resolve().parents[3]


def churn(root, since=None):
    """path (str, repo-relative) -> dict with commits (int), added (int),
    deleted (int), first_date, last_date (both 'YYYY-MM-DD' strings)."""
    args = ['log', '--no-renames', '--format=@@%H %ad', '--date=short',
             '--numstat']
    if since:
        args.append(f'--since={since}')
    args += ['--', 'wiki']

    out = subprocess.run(['git'] + args, cwd=root, capture_output=True,
                          text=True, check=True).stdout

    stats = defaultdict(lambda: {'commits': 0, 'added': 0, 'deleted': 0,
                                  'first_date': None, 'last_date': None})
    date = None
    touched_this_commit = set()

    def flush():
        for path in touched_this_commit:
            file_stats = stats[path]
            file_stats['commits'] += 1
            # git log walks newest-first, so the first date seen for a path
            # is its most recent touch and the last date seen is its oldest.
            if file_stats['last_date'] is None:
                file_stats['last_date'] = date
            file_stats['first_date'] = date

    for line in out.splitlines():
        match = COMMIT_LINE.match(line)
        if match:
            flush()
            date = match.group('date')
            touched_this_commit = set()
            continue
        match = NUMSTAT_LINE.match(line)
        if match and match.group('path').startswith('wiki/'):
            path = match.group('path')
            touched_this_commit.add(path)
            added = match.group('added')
            deleted = match.group('deleted')
            # '-' means git considers the file binary. A wiki/*.md file
            # should never be binary, but numstat can print '-', so count
            # it as 0 rather than crashing on int().
            stats[path]['added'] += int(added) if added != '-' else 0
            stats[path]['deleted'] += int(deleted) if deleted != '-' else 0
    flush()
    return stats


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('repo_root', nargs='?')
    ap.add_argument('--since')
    ap.add_argument('--top', type=int, default=15)
    ap.add_argument('--min-commits', type=int, default=2)
    # argparse chokes on a positional that looks like a flag; repo_root is
    # resolved separately (falling back to the script's own repo) so
    # --since/--top/--min-commits work with or without an explicit
    # repo-root argument ahead of them.
    args = ap.parse_args()

    root = (pathlib.Path(args.repo_root).resolve() if args.repo_root
            else repo_root(sys.argv))

    stats = churn(root, since=args.since)
    rows = [(path, file_stats) for path, file_stats in stats.items()
            if file_stats['commits'] >= args.min_commits]
    rows.sort(key=lambda row: (row[1]['commits'], row[1]['added'] + row[1]['deleted']),
               reverse=True)

    if not rows:
        print(f"wiki_churn: no page touched >= {args.min_commits} times"
              f"{f' since {args.since}' if args.since else ''}")
        return

    width = max(len(path) for path, _ in rows[:args.top])
    print(f"{'page':{width}}  {'commits':>7}  {'+/-':>9}  {'first':>10}  {'last':>10}")
    for path, file_stats in rows[:args.top]:
        churn_str = f"+{file_stats['added']}/-{file_stats['deleted']}"
        print(f"{path:{width}}  {file_stats['commits']:>7}  {churn_str:>9}  "
              f"{file_stats['first_date']:>10}  {file_stats['last_date']:>10}")

    if len(rows) > args.top:
        print(f"... and {len(rows) - args.top} more page"
              f"{'s' if len(rows) - args.top != 1 else ''} at or above "
              f"--min-commits {args.min_commits}")


if __name__ == '__main__':
    main()

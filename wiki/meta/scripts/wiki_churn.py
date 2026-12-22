#!/usr/bin/env python3
"""Rank wiki/ pages by how often commits change them, to find a page with a
claim that someone must update by hand after unrelated changes. The usual
fix is to delete the claim and point at the source, or to make it a
generated region.

The script only ranks and prints; it never fails a build or blocks a
commit. A commit count can't say why a page keeps changing, so read the
page: it may describe something that is still being built, or repeat a
number that goes out of date.

    wiki_churn.py [repo-root] [--since DATE] [--top N] [--min-commits N]

--since DATE       Only count commits on/after DATE (git's own date syntax,
                    e.g. 2026-08-01 or "3 weeks ago"). Default: full history.
--top N            Print only the N highest-churn pages. Default: 15.
--min-commits N    Omit pages touched fewer than N times -- a page edited
                    once or twice isn't churning, it's just recent.
                    Default: 2.

Known limit: git runs with --no-renames, so a renamed page shows as two
lower counts, one for each name. `git log --follow` could join them, but it
follows one path at a time, so it would need one `git log` call per page
instead of one for the whole wiki.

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
    # The script finds repo_root itself, with its own repo as the default,
    # so --since, --top and --min-commits work with or without a repo-root
    # argument before them.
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

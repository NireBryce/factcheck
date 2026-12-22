"""The recent-pages tables: the newest-changed and newest-created wiki pages.

The rows, page paths and sources come from wiki/meta/scripts/recent_pages.py,
whose docstring says what each table counts and why. This file is not
named recent_pages.py: factcheck puts a plugin's own directory first on
sys.path, so a same-named plugin would shadow the module it imports.

Changing a wiki page's `_Last modified:` line, or adding a page under
wiki/, makes a table stale; the `generated` check then fails until
`python3 -m factcheck fix-generated wiki/meta/recent-pages.md` runs.
.githooks/pre-commit runs that when a commit stages a wiki page, so in a
clone with the git hooks turned on, the same commit updates the tables.

Loaded through .agents/factcheck's `[plugins]`; adapted from nixos-configs'
tools/docchecks/recent_regions.py.
"""
import pathlib
import sys

from factcheck import genregions
from factcheck.genregions import GenError, Region

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]
                       / 'wiki' / 'meta' / 'scripts'))
import recent_pages  # noqa: E402


def _rows(rows_fn):
    """`rows_fn` with its HistoryError reported as a GenError, so missing
    git history is a finding, not a traceback."""
    def rows(root):
        try:
            yield from rows_fn(root)
        except recent_pages.HistoryError as error:
            raise GenError(str(error)) from error
    return rows


def register():
    genregions.register(Region(
        'recently-changed', recent_pages.PAGE,
        recent_pages.CHANGED_SOURCE, recent_pages.CHANGED_HEADERS, 'Path', [],
        _rows(recent_pages.changed_rows), tool_name='`factcheck fix-generated`'))
    genregions.register(Region(
        'recently-created', recent_pages.PAGE,
        recent_pages.CREATED_SOURCE, recent_pages.CREATED_HEADERS, 'Path', [],
        _rows(recent_pages.created_rows), tool_name='`factcheck fix-generated`'))


register()

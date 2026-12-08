#!/usr/bin/env python3
"""Fixture tests for recent_pages.py, the rows of the recent-pages tables.

Builds a git repo in a temp directory with commits at chosen dates and
checks ordering, limits, exclusions, renames, deletions, uncommitted pages
and the shallow-clone refusal. The fixture's git calls ignore the user's
global and system git config, so a `commit.gpgsign` there can't prompt a
signing agent. Pure stdlib; scripts/check runs it with the rest of the
suite.
"""
import datetime
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]
                       / 'wiki' / 'meta' / 'scripts'))
import recent_pages  # noqa: E402

TODAY = datetime.date(2026, 12, 5)


def page(title, date='2026-01-01'):
    return f'# {title}\n\n_Last modified: {date}_\n\ntext\n'


class Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.env = {**recent_pages.git_env(), 'GIT_CONFIG_GLOBAL': os.devnull,
                    'GIT_CONFIG_NOSYSTEM': '1'}
        self.git('init', '-q')
        patcher = mock.patch.object(recent_pages, 'today', return_value=TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def git(self, *args, date=None):
        env = dict(self.env)
        if date:
            env['GIT_AUTHOR_DATE'] = env['GIT_COMMITTER_DATE'] = f'{date}T12:00:00'
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t',
                        '-c', 'user.email=t@t', *args],
                       check=True, env=env, capture_output=True)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, date):
        self.git('add', '-A')
        self.git('commit', '-q', '--no-verify', '-m', date, date=date)

    def changed(self):
        return [(row_id, cells['Last modified'])
                for row_id, cells in recent_pages.changed_rows(self.root)]

    def created(self):
        return [(row_id, cells['Created'])
                for row_id, cells in recent_pages.created_rows(self.root)]


class Changed(Repo):
    def test_newest_first_ties_by_path_and_capped(self):
        for number in range(20):
            self.write(f'wiki/p{number:02}.md',
                       page(f'P{number}', f'2026-11-{number + 1:02}'))
        self.write('wiki/a-tie.md', page('Tie', '2026-11-20'))
        rows = self.changed()
        self.assertEqual(len(rows), recent_pages.CHANGED_LIMIT)
        self.assertEqual(rows[:3], [('`wiki/a-tie.md`', '2026-11-20'),
                                    ('`wiki/p19.md`', '2026-11-20'),
                                    ('`wiki/p18.md`', '2026-11-19')])

    def test_siblings_own_pages_and_undated_pages_are_left_out(self):
        self.write('wiki/x.md', page('X', '2026-11-01'))
        self.write('wiki/x-for-agents.md', page('X agents', '2026-11-02'))
        self.write(recent_pages.CHANGED_PAGE, page('Changed', '2026-11-03'))
        self.write(recent_pages.CREATED_PAGE, page('Created', '2026-11-03'))
        self.write('wiki/undated.md', '# U\n')
        self.assertEqual(self.changed(), [('`wiki/x.md`', '2026-11-01')])

    def test_cells_link_relative_to_the_meta_directory(self):
        self.write('wiki/fleet/hosts.md', page('Hosts | fleet'))
        _, cells = next(recent_pages.changed_rows(self.root))
        self.assertEqual(cells['Page'], '[Hosts - fleet](../fleet/hosts.md)')
        self.assertEqual(cells['Path'], '`wiki/fleet/hosts.md`')


class Created(Repo):
    def test_dates_from_history_newest_first_and_capped(self):
        for number in range(7):
            self.write(f'wiki/p{number}.md', page(f'P{number}'))
            self.commit(f'2026-10-0{number + 1}')
        rows = self.created()
        self.assertEqual(len(rows), recent_pages.CREATED_LIMIT)
        self.assertEqual(rows[0], ('`wiki/p6.md`', '2026-10-07'))
        self.assertEqual(rows[-1], ('`wiki/p2.md`', '2026-10-03'))

    def test_same_day_orders_by_commit_then_path(self):
        self.write('wiki/b.md', page('B'))
        self.commit('2026-10-01')
        self.write('wiki/a.md', page('A'))
        self.commit('2026-10-01')
        self.assertEqual([row_id for row_id, _ in self.created()],
                         ['`wiki/a.md`', '`wiki/b.md`'])

    def test_pages_added_in_one_commit_keep_their_uncommitted_order(self):
        for name in ('c', 'a', 'b'):
            self.write(f'wiki/{name}.md', page(name.upper()))
        before = self.created()
        self.commit(TODAY.isoformat())
        self.assertEqual(self.created(), before)
        self.assertEqual([row_id for row_id, _ in before],
                         ['`wiki/a.md`', '`wiki/b.md`', '`wiki/c.md`'])

    def test_a_rename_keeps_the_first_date(self):
        self.write('wiki/old.md', page('Moved'))
        self.commit('2026-09-01')
        (self.root / 'wiki/sub').mkdir()
        self.git('mv', 'wiki/old.md', 'wiki/sub/new.md')
        self.commit('2026-10-01')
        self.assertEqual(self.created(), [('`wiki/sub/new.md`', '2026-09-01')])

    def test_a_deleted_page_is_gone(self):
        self.write('wiki/keep.md', page('Keep'))
        self.write('wiki/gone.md', page('Gone'))
        self.commit('2026-09-01')
        self.git('rm', '-q', 'wiki/gone.md')
        self.commit('2026-10-01')
        self.assertEqual(self.created(), [('`wiki/keep.md`', '2026-09-01')])

    def test_an_uncommitted_page_counts_as_today_and_comes_first(self):
        self.write('wiki/old.md', page('Old'))
        self.commit('2026-09-01')
        self.write('wiki/new.md', page('New'))
        self.assertEqual(self.created()[0], ('`wiki/new.md`', '2026-12-05'))

    def test_no_commits_yet_is_every_page_today(self):
        self.write('wiki/a.md', page('A'))
        self.assertEqual(self.created(), [('`wiki/a.md`', '2026-12-05')])

    def test_shallow_clone_is_refused(self):
        self.write('wiki/a.md', page('A'))
        self.commit('2026-09-01')
        self.write('wiki/b.md', page('B'))
        self.commit('2026-10-01')
        clone = self.root / 'clone'
        subprocess.run(['git', 'clone', '-q', '--depth', '1',
                        f'file://{self.root}', str(clone)],
                       check=True, env=self.env, capture_output=True)
        with self.assertRaisesRegex(recent_pages.HistoryError, 'shallow'):
            list(recent_pages.created_rows(clone))

    def test_not_a_git_checkout_is_a_history_error(self):
        plain = self.root / 'plain'
        (plain / 'wiki').mkdir(parents=True)
        with (mock.patch.dict(os.environ,
                              {'GIT_CEILING_DIRECTORIES': str(self.root)}),
              self.assertRaises(recent_pages.HistoryError)):
            list(recent_pages.created_rows(plain))


if __name__ == '__main__':
    unittest.main()

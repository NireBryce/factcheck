""".githooks/pre-commit: a staged wiki page makes it regenerate the
recent-pages tables and stage them; a commit with no wiki page leaves
them alone. Runs a copy of the hook in a throwaway repo, with a stub
python3 on PATH standing in for `python3 -m factcheck fix-generated`, so
the real checkout is never written."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ['wiki/meta/recently-changed.md', 'wiki/meta/recently-created.md']
STUB = """#!/bin/sh
# Writes each page argument, as fix-generated would rewrite it.
for arg in "$@"; do
    case "$arg" in wiki/*) echo regenerated > "$arg" ;; esac
done
"""


class PreCommit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / 'repo'
        (self.repo / '.githooks').mkdir(parents=True)
        (self.repo / 'wiki' / 'meta').mkdir(parents=True)
        shutil.copy(ROOT / '.githooks' / 'pre-commit',
                    self.repo / '.githooks' / 'pre-commit')
        bin_dir = Path(tmp.name) / 'bin'
        bin_dir.mkdir()
        (bin_dir / 'python3').write_text(STUB)
        (bin_dir / 'python3').chmod(0o755)
        self.env = {**os.environ, 'PATH': f'{bin_dir}:{os.environ["PATH"]}',
                    'GIT_CONFIG_GLOBAL': os.devnull,
                    'GIT_CONFIG_NOSYSTEM': '1'}
        self.git('init', '-q')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args],
                              env=self.env, check=True, capture_output=True,
                              text=True).stdout

    def run_hook(self):
        subprocess.run([str(self.repo / '.githooks' / 'pre-commit')],
                       cwd=self.repo, env=self.env, check=True)

    def test_staged_wiki_page_regenerates_and_stages_the_tables(self):
        (self.repo / 'wiki' / 'page.md').write_text('# Page\n')
        self.git('add', 'wiki/page.md')
        self.run_hook()
        staged = self.git('diff', '--cached', '--name-only').split()
        self.assertEqual(sorted(staged), sorted(['wiki/page.md', *PAGES]))

    def test_commit_without_a_wiki_page_leaves_them_alone(self):
        (self.repo / 'notes.txt').write_text('x\n')
        self.git('add', 'notes.txt')
        self.run_hook()
        self.assertEqual(self.git('diff', '--cached', '--name-only').split(),
                         ['notes.txt'])
        self.assertFalse((self.repo / PAGES[0]).exists())


if __name__ == '__main__':
    unittest.main()
